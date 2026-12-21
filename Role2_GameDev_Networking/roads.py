import math

import numpy as np

STEP = 2.0      # metres between two points on a road


def smooth(corners, closed, rounds=5):
    """Cut every corner off again and again until the line looks like a curve."""
    points = [np.array(c, dtype=float) for c in corners]
    for _ in range(rounds):
        after = points[1:] + points[:1] if closed else points[1:]
        cut = [p for a, b in zip(points, after) for p in (0.75 * a + 0.25 * b, 0.25 * a + 0.75 * b)]
        points = cut if closed else [points[0]] + cut + [points[-1]]
    return points


class Road:
    """The centre line of a road, as evenly spaced points. half is half of its width."""

    def __init__(self, corners, closed=False, half=7.0, straight=False):
        points = np.array(corners if straight else smooth(corners, closed), dtype=float)
        self.half = half
        if closed:
            points = np.vstack([points, points[:1]])
        travelled = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
        self.length = travelled[-1]
        self.closed = closed
        count = round(self.length / STEP) + 1
        even = np.linspace(0, self.length, count)
        self.points = np.column_stack([np.interp(even, travelled, points[:, i]) for i in (0, 1)])
        if closed:
            self.points = self.points[:-1]      # the last point is the first one again
        self.pieces = count - 1

    def spot(self, i, offset=0.0):
        """Point number i, moved sideways (+ is right). Returns x, z and the heading in degrees."""
        n = len(self.points)
        if self.closed:
            here, before, after = self.points[i % n], self.points[(i - 1) % n], self.points[(i + 1) % n]
        else:
            here, before, after = self.points[i], self.points[max(i - 1, 0)], self.points[min(i + 1, n - 1)]
        dx, dz = after - before
        size = math.hypot(dx, dz)
        return (float(here[0] + offset * dz / size), float(here[1] - offset * dx / size),
                math.degrees(math.atan2(dx, dz)))
