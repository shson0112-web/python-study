"""Q13: diameter 50 mm, tangential cruise speed 5 mm/s, one CCW turn."""

import math
from path_common import arguments, profile, save_outputs

RADIUS = 25.0
CENTER = (25.0, 0.0)  # Chosen so the path starts at (0, 0).
SPEED = 5.0


def generate(accel=4.0, dt=0.01):
    rows = []
    length = 2 * math.pi * RADIUS
    for t, s in profile(length, SPEED, accel, dt):
        theta = math.pi + s / RADIUS
        x = CENTER[0] + RADIUS * math.cos(theta)
        y = CENTER[1] + RADIUS * math.sin(theta)
        if s == 0 or s == length:
            x, y = 0.0, 0.0
        rows.append((t, x, y))
    return rows


if __name__ == "__main__":
    args = arguments(__doc__, "q13_circle.csv")
    save_outputs(generate(args.accel, args.dt), args.output, "Q13 Circle")
