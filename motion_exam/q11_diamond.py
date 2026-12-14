"""Q11: diamond at 5 mm/s; stop at every corner."""

import math
from path_common import arguments, profile, save_outputs

POINTS = [(0, 0), (25, 25), (50, 0), (25, -25), (0, 0)]
SPEED = 5.0


def generate(accel=4.0, dt=0.01):
    rows = []
    for (x0, y0), (x1, y1) in zip(POINTS, POINTS[1:]):
        length = math.hypot(x1 - x0, y1 - y0)
        offset = rows[-1][0] if rows else 0.0
        for t, s in profile(length, SPEED, accel, dt):
            if rows and t == 0:
                continue
            ratio = s / length
            rows.append((offset + t, x0 + ratio * (x1 - x0), y0 + ratio * (y1 - y0)))
    return rows


if __name__ == "__main__":
    args = arguments(__doc__, "q11_diamond.csv")
    save_outputs(generate(args.accel, args.dt), args.output, "Q11 Diamond")
