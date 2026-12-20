import numpy as np

RAY_ANGLES = np.radians(np.linspace(-90, 90, 9))  # right to left, relative to the heading
MAX_RANGE = 40.0        # metres
FOG_RANGE = 12.0        # shorter range when it is foggy
NOISE_STD = 1.0         # metres of random error when noise is on


def ray_distance(origin, angle, wall_starts, wall_ends, max_range):
    """Distance from origin to the nearest wall in one direction, up to max_range."""
    direction = np.array([np.cos(angle), np.sin(angle)])
    walls = wall_ends - wall_starts
    to_start = wall_starts - origin

    # Solve origin + d * direction = wall_start + u * wall for every wall at once.
    cross = direction[0] * walls[:, 1] - direction[1] * walls[:, 0]
    cross = np.where(np.abs(cross) < 1e-9, np.nan, cross)  # nan = parallel, never hits
    d = (to_start[:, 0] * walls[:, 1] - to_start[:, 1] * walls[:, 0]) / cross
    u = (to_start[:, 0] * direction[1] - to_start[:, 1] * direction[0]) / cross

    # A real hit is in front of the car (d >= 0) and on the wall piece (0 <= u <= 1).
    hits = d[(d >= 0) & (u >= 0) & (u <= 1)]
    return min(float(hits.min()), max_range) if len(hits) else max_range


def read_sensors(car, track, fog=False, noise=False, rng=None):
    """Return the 9 ray distances in metres. rng is needed when noise is on."""
    max_range = FOG_RANGE if fog else MAX_RANGE
    origin = np.array([car.x, car.y])
    distances = np.array([
        ray_distance(origin, car.heading + angle, track.wall_starts, track.wall_ends, max_range)
        for angle in RAY_ANGLES
    ])
    if noise:
        distances += rng.normal(0, NOISE_STD, len(distances))
        distances = np.clip(distances, 0, max_range)
    return distances
