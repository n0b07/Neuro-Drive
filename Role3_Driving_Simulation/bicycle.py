import math

WHEELBASE = 2.5                 # metres between the front and rear axle
MAX_STEER = math.radians(30)    # steering limit of the front wheel
ACCELERATION = 8.0              # m/s^2 at full throttle
DRAG = 0.4                      # speed lost per second, as a fraction of the speed
MAX_REVERSE = 5.0               # m/s


class Bicycle:
    """Kinematic bicycle model: the car is one front wheel and one rear wheel."""

    def __init__(self, x, y, heading):
        self.x = x
        self.y = y
        self.heading = heading  # radians, 0 points along +x, positive turns left
        self.speed = 0.0
        self.steer = 0.0

    def update(self, throttle, steering, dt):
        """Move the car by dt seconds. throttle and steering are from -1 to 1."""
        throttle = max(-1.0, min(1.0, throttle))
        self.steer = max(-1.0, min(1.0, steering)) * MAX_STEER

        self.speed += (throttle * ACCELERATION - DRAG * self.speed) * dt
        self.speed = max(self.speed, -MAX_REVERSE)

        # The more the front wheel is turned, the faster the heading changes.
        self.heading += self.speed / WHEELBASE * math.tan(self.steer) * dt
        self.x += self.speed * math.cos(self.heading) * dt
        self.y += self.speed * math.sin(self.heading) * dt
