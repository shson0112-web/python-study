"""Path planning for the XY table: targets every 0.01 s.

Two kinds of path:
  Waypoints  (0,0) -> (50,50) -> (0,25) ...
      Each straight segment gets its own trapezoidal speed profile, so the table
      stops at every waypoint and then starts the next segment.
  Circle     starts at a point on the circle, center given, one turn (or part of one).
      One trapezoidal profile along the arc length s; the angle is s / r.

Every path object has
  targets(dt)          -> t, x, y arrays (dt = 0.01 s), ends with a hold at the last point
  contour_error(x, y)  -> shortest distance from each actual point to the target path
  outline()            -> x, y of the ideal path for plotting
"""

import math

import numpy as np

DT = 0.01           # control period [s]
HOLD_S = 1.0        # stay at the end point this long, so the table can settle


def trapezoid(length, speed, accel, dt=DT):
    """Distance s(t) along a path of this length: accelerate, cruise, decelerate (stop at the end).
    Short moves that cannot reach the speed become a triangle."""
    if length <= 0:
        return np.zeros(1)
    peak = min(speed, math.sqrt(length * accel))        # triangle if there is no room to cruise
    ramp = peak / accel                                   # time to reach the peak speed
    cruise = length / peak - ramp                         # time at the peak speed (>= 0)
    total = 2 * ramp + cruise
    t = np.arange(0, total + dt / 2, dt)
    s = np.where(t < ramp, 0.5 * accel * t ** 2,
         np.where(t < ramp + cruise, 0.5 * accel * ramp ** 2 + peak * (t - ramp),
                  length - 0.5 * accel * np.clip(total - t, 0, None) ** 2))
    s[-1] = length                                        # land exactly on the end point
    return np.clip(s, 0, length)


def _hold(x, y, dt):
    n = int(round(HOLD_S / dt))
    return np.append(x, np.full(n, x[-1])), np.append(y, np.full(n, y[-1]))


class Waypoints:
    def __init__(self, points, speed, accel, dwell=0.0):
        self.points = np.asarray(points, dtype=float)
        if self.points.ndim != 2 or self.points.shape[1] != 2 or len(self.points) < 2:
            raise ValueError("give at least two (x, y) points")
        if not np.allclose(self.points[0], 0):
            raise ValueError("the first point must be (0, 0): the start position is the origin")
        self.speed, self.accel, self.dwell = speed, accel, dwell

    def targets(self, dt=DT):
        xs, ys = [np.array([0.0])], [np.array([0.0])]
        for p, q in zip(self.points[:-1], self.points[1:]):
            s = trapezoid(np.hypot(*(q - p)), self.speed, self.accel, dt)
            u = (q - p) / max(np.hypot(*(q - p)), 1e-12)          # unit direction of this segment
            xs.append(p[0] + s[1:] * u[0])
            ys.append(p[1] + s[1:] * u[1])
            n = int(round(self.dwell / dt))                        # optional extra stop at the waypoint
            xs.append(np.full(n, q[0])); ys.append(np.full(n, q[1]))
        x, y = _hold(np.concatenate(xs), np.concatenate(ys), dt)
        return np.arange(len(x)) * dt, x, y

    def contour_error(self, x, y):
        """Shortest distance to any segment of the polyline."""
        pts = np.column_stack((x, y))[:, None, :]                  # N x 1 x 2
        a, b = self.points[:-1][None], self.points[1:][None]       # 1 x M x 2
        ab = b - a
        u = np.clip(np.sum((pts - a) * ab, axis=2) / np.maximum(np.sum(ab * ab, axis=2), 1e-12), 0, 1)
        nearest = a + u[..., None] * ab
        return np.min(np.linalg.norm(pts - nearest, axis=2), axis=1)

    def outline(self):
        return self.points[:, 0], self.points[:, 1]

    def describe(self):
        pts = " -> ".join(f"({p[0]:g}, {p[1]:g})" for p in self.points)
        return f"Waypoints {pts}, {self.speed:g} mm/s, {self.accel:g} mm/s^2"


class Circle:
    def __init__(self, center, speed, accel, start=(0.0, 0.0), turns=1.0, ccw=True):
        self.center = np.asarray(center, dtype=float)
        self.start = np.asarray(start, dtype=float)
        if not np.allclose(self.start, 0):
            raise ValueError("the circle must start at (0, 0): the start position is the origin")
        self.radius = float(np.hypot(*(self.start - self.center)))
        if self.radius <= 0:
            raise ValueError("the start point must not be the center")
        self.angle0 = math.atan2(*(self.start - self.center)[::-1])   # angle of the start point
        self.speed, self.accel, self.turns = speed, accel, turns
        self.direction = 1 if ccw else -1

    def _point(self, s):
        angle = self.angle0 + self.direction * s / self.radius
        return self.center[0] + self.radius * np.cos(angle), self.center[1] + self.radius * np.sin(angle)

    def targets(self, dt=DT):
        s = trapezoid(2 * math.pi * self.radius * self.turns, self.speed, self.accel, dt)
        x, y = self._point(s)
        x, y = x - self.start[0], y - self.start[1]                # start point is exactly (0, 0)
        x[0], y[0] = 0.0, 0.0
        x, y = _hold(x, y, dt)
        return np.arange(len(x)) * dt, x, y

    def contour_error(self, x, y):
        """| distance to the center - radius | (for a full turn; a part turn also checks the end points)."""
        d = np.abs(np.hypot(x - self.center[0], y - self.center[1]) - self.radius)
        if self.turns >= 1:
            return d
        # part of a circle: outside the arc the nearest point is an end point
        angle = np.arctan2(y - self.center[1], x - self.center[0])
        swept = self.direction * (angle - self.angle0) % (2 * math.pi)
        on_arc = swept <= 2 * math.pi * self.turns
        ends = [np.array(self._point(0.0)), np.array(self._point(2 * math.pi * self.radius * self.turns))]
        to_end = np.min([np.hypot(x - e[0], y - e[1]) for e in ends], axis=0)
        return np.where(on_arc, d, to_end)

    def outline(self):
        return self._point(np.linspace(0, 2 * math.pi * self.radius * self.turns, 400))

    def describe(self):
        way = "CCW" if self.direction > 0 else "CW"
        return (f"Circle center ({self.center[0]:g}, {self.center[1]:g}), r {self.radius:g} mm, "
                f"{self.turns:g} turn {way}, {self.speed:g} mm/s, {self.accel:g} mm/s^2")


def save_targets(path, t, x, y):
    with open(path, "w") as f:
        f.write("Time (s),Target X (mm),Target Y (mm)\n")
        for row in zip(t, x, y):
            f.write("%.2f,%.5f,%.5f\n" % row)
