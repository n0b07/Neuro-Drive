import numpy as np

HALF_WIDTH = 5.0            # metres from the centre line to the edge of the road
CORNERS = 14                # random corner points per track
MIN_RADIUS, MAX_RADIUS = 35.0, 85.0
POINT_SPACING = 2.0         # metres between points on the finished centre line


class Track:
    """A closed-loop road. The same seed always gives the same road."""

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        while True:
            self.centre = space_evenly(round_corners(random_corners(rng)))
            self.left, self.right = road_edges(self.centre)
            if self._is_drivable():
                break

        # Each wall segment joins one edge point to the next one.
        self.wall_starts = np.concatenate([self.left, self.right])
        self.wall_ends = np.concatenate(
            [np.roll(self.left, -1, axis=0), np.roll(self.right, -1, axis=0)]
        )

    def start_pose(self):
        """Return x, y and heading at the start of the loop."""
        x, y = self.centre[0]
        dx, dy = self.centre[1] - self.centre[0]
        return float(x), float(y), float(np.arctan2(dy, dx))

    def distance_from_centre(self, x, y):
        """Shortest distance from a point to the centre line."""
        point = np.array([x, y])
        segments = np.roll(self.centre, -1, axis=0) - self.centre
        along = np.sum((point - self.centre) * segments, axis=1) / np.sum(segments**2, axis=1)
        nearest = self.centre + np.clip(along, 0, 1)[:, None] * segments
        return float(np.linalg.norm(point - nearest, axis=1).min())

    def _is_drivable(self):
        """Reject roads that are too tight or run into themselves."""
        # In a corner that is too tight, the inner edge runs backwards and crosses itself.
        road = np.roll(self.centre, -1, axis=0) - self.centre
        for edge in (self.left, self.right):
            along_edge = np.roll(edge, -1, axis=0) - edge
            if (np.sum(road * along_edge, axis=1) <= 0).any():
                return False

        # Every edge point must stay half a road away from the whole centre line.
        edges = np.concatenate([self.left, self.right])
        return all(self.distance_from_centre(x, y) > 0.95 * HALF_WIDTH for x, y in edges)


def random_corners(rng):
    """Go once around a circle, placing each corner at a random distance from the middle."""
    step = 2 * np.pi / CORNERS
    angles = step * (np.arange(CORNERS) + rng.uniform(-0.25, 0.25, CORNERS))
    radii = rng.uniform(MIN_RADIUS, MAX_RADIUS, CORNERS)
    return np.column_stack([radii * np.cos(angles), radii * np.sin(angles)])


def round_corners(points, times=5):
    """Replace each corner with two points, 1/4 and 3/4 along each side."""
    for _ in range(times):
        following = np.roll(points, -1, axis=0)
        quarter = 0.75 * points + 0.25 * following
        three_quarter = 0.25 * points + 0.75 * following
        points = np.stack([quarter, three_quarter], axis=1).reshape(-1, 2)
    return points


def space_evenly(points):
    closed = np.vstack([points, points[:1]])
    lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    distance = np.concatenate([[0], np.cumsum(lengths)])
    even = np.linspace(0, distance[-1], int(distance[-1] / POINT_SPACING), endpoint=False)
    return np.column_stack(
        [np.interp(even, distance, closed[:, 0]), np.interp(even, distance, closed[:, 1])]
    )


def road_edges(centre):
    """Move the centre line sideways to get the left and right edges."""
    tangent = np.roll(centre, -1, axis=0) - np.roll(centre, 1, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    normal = np.column_stack([-tangent[:, 1], tangent[:, 0]])
    return centre + HALF_WIDTH * normal, centre - HALF_WIDTH * normal
