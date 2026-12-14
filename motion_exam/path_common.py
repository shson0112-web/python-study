"""Motor-free trajectory generation. Units: mm and seconds; standard library only."""

import csv
import math
from pathlib import Path


def profile(length, speed, accel, dt):
    """Sample rest-to-rest trapezoidal (or triangular) path distance."""
    if any(not math.isfinite(v) or v <= 0 for v in (length, speed, accel, dt)):
        raise ValueError("length, speed, accel and dt must be positive and finite")
    peak = min(speed, math.sqrt(length * accel))
    ramp = peak / accel
    cruise = max(0.0, (length - peak * ramp) / peak)
    duration = 2 * ramp + cruise
    # Keep a fixed control period; hold the endpoint on the last sample.
    for i in range(math.ceil(duration / dt) + 1):
        t = i * dt
        if t >= duration:
            s = length
        elif t < ramp:
            s = 0.5 * accel * t * t
        elif t < ramp + cruise:
            s = 0.5 * peak * ramp + peak * (t - ramp)
        else:
            s = length - 0.5 * accel * (duration - t) ** 2
        yield t, s


def save_outputs(rows, output, title):
    """Write t,x,y CSV and an SVG of the planned path, not measured motion."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["t", "x", "y"])
        writer.writerows(tuple(f"{v:.9f}" for v in row) for row in rows)

    xs, ys = [r[1] for r in rows], [r[2] for r in rows]
    xmin, xmax, ymin, ymax = min(xs), max(xs), min(ys), max(ys)
    scale = 440 / max(xmax - xmin, ymax - ymin, 1)
    def project(x, y):
        return 300 + (x - (xmin + xmax) / 2) * scale, 300 - (y - (ymin + ymax) / 2) * scale
    points = " ".join(f"{px:.2f},{py:.2f}" for _, x, y in rows for px, py in [project(x, y)])
    sx, sy = project(rows[0][1], rows[0][2])
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 600 600">
<rect width="600" height="600" fill="white"/>
<text x="300" y="30" text-anchor="middle" font-family="sans-serif" font-size="18">{title} — planned path</text>
<polyline points="{points}" fill="none" stroke="#2563eb" stroke-width="3"/>
<circle cx="{sx}" cy="{sy}" r="5" fill="#dc2626"/>
<text x="300" y="565" text-anchor="middle" font-family="sans-serif" font-size="14">X: {xmin:.1f} to {xmax:.1f} mm; Y: {ymin:.1f} to {ymax:.1f} mm</text>
<text x="300" y="588" text-anchor="middle" font-family="sans-serif" font-size="14">Equal axis scale | red: start/end | {rows[-1][0]:.2f} s</text>
</svg>'''
    output.with_suffix(".svg").write_text(svg, encoding="utf-8")
    print(f"CSV: {output.resolve()}")
    print(f"SVG: {output.with_suffix('.svg').resolve()}")
    print(f"Samples: {len(rows)}, duration: {rows[-1][0]:.2f} s")


def arguments(description, filename):
    import argparse
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--accel", type=float, default=4.0, help="path acceleration, mm/s^2")
    parser.add_argument("--dt", type=float, default=0.01, help="sample period, s")
    parser.add_argument("--output", default=str(Path(__file__).with_name(filename)))
    return parser.parse_args()
