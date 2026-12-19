import gymnasium as gym
import numpy as np
from gymnasium import spaces

ROAD_HALF_WIDTH = 5.0       # metres from the centre line to the edge of the road
CAR_RADIUS = 1.0            # the car is treated as a circle for collisions
WHEELBASE = 2.5
MAX_SPEED = 15.0            # m/s
MAX_STEER = np.radians(30)
ACCELERATION = 5.0          # m/s^2 at full throttle
DRAG = 0.1                  # fraction of speed lost per second
DT = 0.1                    # seconds per step

RAY_ANGLES = np.radians([-90, -45, 0, 45, 90])  # relative to the car's heading
MAX_RANGE = 30.0

CRASH_PENALTY = 20.0
MAX_STEPS = 1000

# Rough corners of the track in metres, in driving order. build_track rounds them.
TRACK_CORNERS = [
    (20, 0), (50, 0), (62, 14), (80, 14), (92, 0), (120, 0), (140, 22), (120, 44),
    (94, 36), (78, 52), (96, 74), (76, 94), (50, 84), (46, 44), (22, 36), (10, 58),
    (20, 84), (-6, 100), (-30, 80), (-20, 48), (-44, 34), (-40, 6), (-14, 0),
]
POINT_SPACING = 2.0


def build_track():
    """Return the centre line, left edge and right edge of a closed loop."""
    centre = np.array(TRACK_CORNERS, dtype=float)
    # Round the corners: replace each one with two points, 1/4 and 3/4 along each side.
    for _ in range(5):
        following = np.roll(centre, -1, axis=0)
        quarter = 0.75 * centre + 0.25 * following
        three_quarter = 0.25 * centre + 0.75 * following
        centre = np.stack([quarter, three_quarter], axis=1).reshape(-1, 2)

    # Space the points evenly, about 2 m apart.
    closed = np.vstack([centre, centre[:1]])
    lengths = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    distance = np.concatenate([[0], np.cumsum(lengths)])
    even = np.linspace(0, distance[-1], int(distance[-1] / POINT_SPACING), endpoint=False)
    centre = np.column_stack(
        [np.interp(even, distance, closed[:, 0]), np.interp(even, distance, closed[:, 1])]
    )

    # Move the centre line sideways to get the two edges.
    tangent = np.roll(centre, -1, axis=0) - np.roll(centre, 1, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
    normal = np.column_stack([-tangent[:, 1], tangent[:, 0]])
    return centre, centre + ROAD_HALF_WIDTH * normal, centre - ROAD_HALF_WIDTH * normal


def ray_distance(origin, direction, starts, ends):
    """Distance from origin along direction to the nearest wall segment."""
    walls = ends - starts
    to_start = starts - origin
    # Solve origin + d * direction = start + u * wall for every wall at once.
    cross = direction[0] * walls[:, 1] - direction[1] * walls[:, 0]
    cross = np.where(np.abs(cross) < 1e-9, np.nan, cross)  # nan = parallel, never hits
    d = (to_start[:, 0] * walls[:, 1] - to_start[:, 1] * walls[:, 0]) / cross
    u = (to_start[:, 0] * direction[1] - to_start[:, 1] * direction[0]) / cross
    hits = d[(d >= 0) & (u >= 0) & (u <= 1)]
    return min(hits.min(), MAX_RANGE) if len(hits) else MAX_RANGE


class CarEnv(gym.Env):
    """A 2D car that has to drive one lap of a closed track."""

    def __init__(self):
        # 5 ray distances and speed are scaled to 0..1, previous steering is -1..1
        self.observation_space = spaces.Box(
            low=np.array([0, 0, 0, 0, 0, 0, -1], dtype=np.float32),
            high=np.ones(7, dtype=np.float32),
        )
        # steering (+1 = full left), throttle (-1 = full brake)
        self.action_space = spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float32)

        self.centre, self.left, self.right = build_track()
        self.segments = np.roll(self.centre, -1, axis=0) - self.centre
        self.segment_lengths = np.linalg.norm(self.segments, axis=1)
        self.distance_at = np.concatenate([[0], np.cumsum(self.segment_lengths)[:-1]])
        self.track_length = self.segment_lengths.sum()

        self.wall_starts = np.concatenate([self.left, self.right])
        self.wall_ends = np.concatenate(
            [np.roll(self.left, -1, axis=0), np.roll(self.right, -1, axis=0)]
        )

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)  # seeds self.np_random
        i = self.np_random.integers(len(self.centre))
        self.position = self.centre[i].copy()
        road_heading = np.arctan2(self.segments[i, 1], self.segments[i, 0])
        self.heading = road_heading + self.np_random.uniform(-0.1, 0.1)
        self.speed = 0.0
        self.steering = 0.0
        self.steps = 0
        self.travelled = 0.0
        self.track_distance, _ = self._locate()
        return self._observation(), self._info(crashed=False)

    def step(self, action):
        steering, throttle = np.clip(action, -1.0, 1.0)
        self.steering = float(steering)

        self.speed += (throttle * ACCELERATION - DRAG * self.speed) * DT
        self.speed = float(np.clip(self.speed, 0.0, MAX_SPEED))
        self.heading += self.speed / WHEELBASE * np.tan(self.steering * MAX_STEER) * DT
        self.position += self.speed * DT * np.array([np.cos(self.heading), np.sin(self.heading)])
        self.steps += 1

        track_distance, off_centre = self._locate()
        # Wrap the difference so crossing the start of the loop is not a jump.
        half = self.track_length / 2
        progress = (track_distance - self.track_distance + half) % self.track_length - half
        self.track_distance = track_distance
        self.travelled += progress

        crashed = bool(off_centre > ROAD_HALF_WIDTH - CAR_RADIUS)
        info = self._info(crashed)
        reward = float(progress - CRASH_PENALTY * crashed)
        terminated = crashed or info["lap_done"]
        truncated = self.steps >= MAX_STEPS and not terminated
        return self._observation(), reward, terminated, truncated, info

    def _locate(self):
        """Return distance along the centre line, and distance away from it."""
        offset = self.position - self.centre
        along = np.sum(offset * self.segments, axis=1) / self.segment_lengths**2
        along = np.clip(along, 0, 1)
        nearest = self.centre + along[:, None] * self.segments
        gaps = np.linalg.norm(self.position - nearest, axis=1)
        i = gaps.argmin()
        return self.distance_at[i] + along[i] * self.segment_lengths[i], gaps[i]

    def _observation(self):
        rays = []
        for angle in self.heading + RAY_ANGLES:
            direction = np.array([np.cos(angle), np.sin(angle)])
            rays.append(ray_distance(self.position, direction, self.wall_starts, self.wall_ends))
        rays = np.array(rays) / MAX_RANGE
        return np.array([*rays, self.speed / MAX_SPEED, self.steering], dtype=np.float32)

    def _info(self, crashed):
        return {
            "progress": float(np.clip(self.travelled / self.track_length, 0, 1)),
            "crashed": crashed,
            "lap_done": bool(not crashed and self.travelled >= self.track_length),
        }
