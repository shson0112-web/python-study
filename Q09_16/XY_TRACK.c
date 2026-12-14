/* XY_TRACK : X/Y position PID that follows a planned reference path.
 *
 * The path is planned in Python (PATH_PLAN.py) and saved as a CSV file:
 *     Time (s),Target X (mm),Target Y (mm)      <- one row every 0.01 s
 * Every 0.01 s this program reads the target of the current time and runs one PID step per axis.
 * The current position at start is (0, 0). One motor revolution = 1 mm.
 *
 * Build: gcc -Wall -O2 -o XY_TRACK XY_TRACK.c -lwiringPi -lm
 * Run:   sudo ./XY_TRACK reference.csv result.csv X_P X_I X_D Y_P Y_I Y_D [counts_per_rev]
 * Output result.csv: Time (s),X (mm),Y (mm),Target X (mm),Target Y (mm)
 */
#include <errno.h>
#include <math.h>
#include <signal.h>
#include <softPwm.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <wiringPi.h>

#define PERIOD_US 10000u        // control period 0.01 s
#define PWM_MAX 100
#define MAX_ROWS 60000          // up to 600 s of reference

typedef struct {
    int encoder_a, encoder_b;
    int pwm_forward, pwm_reverse;
    atomic_int count;
    double kp, ki, kd;
    double integral, previous_error;
} Axis;

static Axis x_axis = {.encoder_a = 17, .encoder_b = 27, .pwm_forward = 19, .pwm_reverse = 26};
static Axis y_axis = {.encoder_a = 23, .encoder_b = 24, .pwm_forward = 20, .pwm_reverse = 21};

static double ref_t[MAX_ROWS], ref_x[MAX_ROWS], ref_y[MAX_ROWS];
static double log_t[MAX_ROWS], log_x[MAX_ROWS], log_y[MAX_ROWS], log_rx[MAX_ROWS], log_ry[MAX_ROWS];
static volatile sig_atomic_t stop_requested;

static void handle_stop(int sig) { (void)sig; stop_requested = 1; }

/* ---------- encoder: every edge of A and B counts +-1 ---------- */
static void count_edge(Axis *axis, int edge_on_a)
{
    int a = digitalRead(axis->encoder_a);
    int b = digitalRead(axis->encoder_b);
    int step = ((a != b) == edge_on_a) ? 1 : -1;
    atomic_fetch_add(&axis->count, step);
}
static void x_edge_a(void) { count_edge(&x_axis, 1); }
static void x_edge_b(void) { count_edge(&x_axis, 0); }
static void y_edge_a(void) { count_edge(&y_axis, 1); }
static void y_edge_b(void) { count_edge(&y_axis, 0); }

static int setup_axis(Axis *axis, void (*edge_a)(void), void (*edge_b)(void))
{
    pinMode(axis->encoder_a, INPUT);
    pinMode(axis->encoder_b, INPUT);
    pullUpDnControl(axis->encoder_a, PUD_OFF);
    pullUpDnControl(axis->encoder_b, PUD_OFF);
    return softPwmCreate(axis->pwm_forward, 0, PWM_MAX) == 0 &&
           softPwmCreate(axis->pwm_reverse, 0, PWM_MAX) == 0 &&
           wiringPiISR(axis->encoder_a, INT_EDGE_BOTH, edge_a) == 0 &&
           wiringPiISR(axis->encoder_b, INT_EDGE_BOTH, edge_b) == 0;
}

/* ---------- PID (same form as the project 1 controller) ---------- */
static int position_control(Axis *axis, double error, double dt)
{
    double derivative = (error - axis->previous_error) / dt;
    axis->integral += error * dt;
    axis->previous_error = error;
    double output = axis->kp * error + axis->ki * axis->integral + axis->kd * derivative;
    if (output > PWM_MAX) return PWM_MAX;
    if (output < -PWM_MAX) return -PWM_MAX;
    return (int)output;
}

static void apply_pwm(const Axis *axis, int output)
{
    if (output >= 0) {
        softPwmWrite(axis->pwm_reverse, 0);
        softPwmWrite(axis->pwm_forward, output);
    } else {
        softPwmWrite(axis->pwm_forward, 0);
        softPwmWrite(axis->pwm_reverse, -output);
    }
}

static void motors_off(void)
{
    apply_pwm(&x_axis, 0);
    apply_pwm(&y_axis, 0);
    delay(100);                 // let the softPwm threads write LOW before exit
}

static double parse_number(const char *arg)
{
    char *end;
    errno = 0;
    double value = strtod(arg, &end);
    if (errno || end == arg || *end || !isfinite(value)) {
        fprintf(stderr, "Invalid number: %s\n", arg);
        exit(EXIT_FAILURE);
    }
    return value;
}

/* Reference file: header row, then time, x, y every 0.01 s from t = 0. */
static int read_reference(const char *path)
{
    FILE *file = fopen(path, "r");
    if (!file) { perror(path); exit(EXIT_FAILURE); }
    char line[256];
    if (!fgets(line, sizeof line, file)) { fprintf(stderr, "%s: empty\n", path); exit(EXIT_FAILURE); }
    int n = 0;
    while (fgets(line, sizeof line, file)) {
        if (n >= MAX_ROWS) { fprintf(stderr, "%s: more than %d rows\n", path, MAX_ROWS); exit(EXIT_FAILURE); }
        if (sscanf(line, "%lf,%lf,%lf", &ref_t[n], &ref_x[n], &ref_y[n]) != 3) {
            fprintf(stderr, "%s: bad row %d: %s", path, n + 2, line);
            exit(EXIT_FAILURE);
        }
        if (fabs(ref_t[n] - n * (PERIOD_US / 1e6)) > 1e-6) {
            fprintf(stderr, "%s: row %d time must be %.2f s (one row every 0.01 s)\n",
                    path, n + 2, n * (PERIOD_US / 1e6));
            exit(EXIT_FAILURE);
        }
        n++;
    }
    fclose(file);
    if (n < 2) { fprintf(stderr, "%s: needs at least 2 rows\n", path); exit(EXIT_FAILURE); }
    return n;
}

int main(int argc, char *argv[])
{
    if (argc != 9 && argc != 10) {
        fprintf(stderr, "Usage: sudo %s reference.csv result.csv X_P X_I X_D Y_P Y_I Y_D [counts_per_rev]\n",
                argv[0]);
        return EXIT_FAILURE;
    }
    int rows = read_reference(argv[1]);
    const char *result_path = argv[2];
    x_axis.kp = parse_number(argv[3]); x_axis.ki = parse_number(argv[4]); x_axis.kd = parse_number(argv[5]);
    y_axis.kp = parse_number(argv[6]); y_axis.ki = parse_number(argv[7]); y_axis.kd = parse_number(argv[8]);
    double counts_per_rev = argc == 10 ? parse_number(argv[9]) : 216.0;
    if (counts_per_rev < 1) { fprintf(stderr, "counts_per_rev must be >= 1\n"); return EXIT_FAILURE; }

    signal(SIGINT, handle_stop);
    signal(SIGTERM, handle_stop);
    if (wiringPiSetupGpio() < 0) return EXIT_FAILURE;
    if (!setup_axis(&x_axis, x_edge_a, x_edge_b) || !setup_axis(&y_axis, y_edge_a, y_edge_b)) {
        fprintf(stderr, "GPIO / PWM / interrupt setup failed\n");
        return EXIT_FAILURE;
    }
    printf("Reference: %d rows (%.2f s), X PID %g %g %g, Y PID %g %g %g\n", rows, ref_t[rows - 1],
           x_axis.kp, x_axis.ki, x_axis.kd, y_axis.kp, y_axis.ki, y_axis.kd);
    fflush(stdout);

    int x_origin = atomic_load(&x_axis.count);      // start position = (0, 0)
    int y_origin = atomic_load(&y_axis.count);
    x_axis.previous_error = ref_x[0];               // no derivative kick at the first step
    y_axis.previous_error = ref_y[0];
    const double dt = PERIOD_US / 1e6;

    unsigned int start = micros();
    unsigned int next = start;
    int k;
    for (k = 0; k < rows && !stop_requested; k++) {
        while ((int)(micros() - next) < 0) { }      // wait for the next 0.01 s tick
        unsigned int now = micros();
        next += PERIOD_US;                          // fixed period, no drift

        double x_mm = (atomic_load(&x_axis.count) - x_origin) / counts_per_rev;
        double y_mm = (atomic_load(&y_axis.count) - y_origin) / counts_per_rev;
        log_t[k] = (now - start) / 1e6;
        log_x[k] = x_mm;           log_y[k] = y_mm;
        log_rx[k] = ref_x[k];      log_ry[k] = ref_y[k];

        apply_pwm(&x_axis, position_control(&x_axis, ref_x[k] - x_mm, dt));
        apply_pwm(&y_axis, position_control(&y_axis, ref_y[k] - y_mm, dt));

        double error = hypot(ref_x[k] - x_mm, ref_y[k] - y_mm);
        if (error > 20.0) {                         // runaway guard (encoder not counting?)
            fprintf(stderr, "Stop: position error %.1f mm at %.2f s. Did you run 'sudo encoder_fix c'?\n",
                    error, log_t[k]);
            k++;
            break;
        }
    }
    motors_off();

    FILE *file = fopen(result_path, "w");
    if (!file) { perror(result_path); return EXIT_FAILURE; }
    const char *uid = getenv("SUDO_UID"), *gid = getenv("SUDO_GID");
    if (uid && gid && fchown(fileno(file), (uid_t)atoi(uid), (gid_t)atoi(gid)) != 0)
        perror("CSV owner");
    fprintf(file, "Time (s),X (mm),Y (mm),Target X (mm),Target Y (mm)\n");
    for (int i = 0; i < k; i++)
        fprintf(file, "%.4f,%.4f,%.4f,%.4f,%.4f\n", log_t[i], log_x[i], log_y[i], log_rx[i], log_ry[i]);
    fclose(file);
    printf("CSV file created: %s\n", result_path);
    return k == rows ? EXIT_SUCCESS : EXIT_FAILURE;
}
