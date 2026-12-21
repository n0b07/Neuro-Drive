import math
import random
from collections import deque

from ursina import Entity, Mesh, Vec3, color, time

GRIP = 15.0             # sideways m/s^2 the tyres can take before they slide
MARKS = 400             # skid mark pieces kept on the road, the oldest disappear first
PUFFS = 60              # most smoke puffs and sparks on screen at once


class Effects(Entity):
    """Tyre smoke, skid marks and crash sparks. Only for looks, they never affect the driving."""

    def __init__(self):
        super().__init__()
        # Puffs are made once and reused, because creating objects while driving is slow.
        self.resting = [Entity(parent=self, model="quad", texture="radial_gradient", billboard=True, enabled=False)
                        for _ in range(PUFFS)]
        self.flying = []
        self.tracks = {}                    # car -> (heading, where its rear wheels were when it slid)
        self.marks = deque(maxlen=MARKS)    # the four corners of every skid mark piece
        self.marks_drawing = Entity(parent=self, color=color.rgba32(16, 16, 20, 150), double_sided=True)
        self.next_smoke = 0.0

    def puff(self, position, velocity, life, size, growth, paint, weight=0.0):
        if self.resting:
            entity = self.resting.pop()
            entity.position, entity.scale, entity.color, entity.enabled = position, size, paint, True
            self.flying.append({"entity": entity, "velocity": velocity, "age": 0.0, "life": life,
                                "size": size, "growth": growth, "alpha": paint[3], "weight": weight})

    def sparks(self, position, strength):
        for _ in range(int(min(16, 4 + strength))):
            velocity = Vec3(random.uniform(-5, 5), random.uniform(2, 7), random.uniform(-5, 5))
            self.puff(position, velocity, random.uniform(0.25, 0.6), random.uniform(0.15, 0.35), 0,
                      color.rgb32(255, random.randint(150, 230), 80), weight=14)

    def tyres(self, car, speed, braking=False):
        """Call once per frame for every car. Leaves marks and smoke if its tyres are sliding."""
        old_heading, old_wheels = self.tracks.get(car, (car.rotation_y, None))
        turned = (car.rotation_y - old_heading + 180) % 360 - 180
        sideways = abs(speed * math.radians(turned)) / max(time.dt, 0.001)
        if sideways < GRIP and not braking:
            self.tracks[car] = (car.rotation_y, None)
            return

        right = car.right * 0.12            # half the width of a tyre
        wheels = [car.position + car.right * side - car.forward * 1.32 for side in (-0.86, 0.86)]
        moved = (wheels[0] - old_wheels[0]).length() if old_wheels else 0
        if old_wheels and 0.4 < moved < 4:  # a bigger jump means the car was moved, not driven
            for old, new in zip(old_wheels, wheels):
                self.marks.append([(p.x, 0.07, p.z) for p in (old - right, old + right, new + right, new - right)])
            self.draw_marks()
        if not old_wheels or moved > 0.4:
            old_wheels = wheels
        self.tracks[car] = (car.rotation_y, old_wheels)

        self.next_smoke -= time.dt
        if self.next_smoke <= 0:
            self.next_smoke = 0.05
            for wheel in wheels:
                self.puff(wheel + Vec3(0, 0.3, 0), Vec3(random.uniform(-0.6, 0.6), 0.9, random.uniform(-0.6, 0.6)),
                          0.9, 0.9, 2.6, color.rgba32(225, 215, 220, 90))

    def draw_marks(self):
        vertices, triangles = [], []
        for corners in self.marks:
            first = len(vertices)
            vertices += corners
            triangles += [first, first + 2, first + 1, first, first + 3, first + 2]
        self.marks_drawing.model = Mesh(vertices=vertices, triangles=triangles)

    def forget(self, car):
        self.tracks.pop(car, None)

    def update(self):
        for puff in self.flying[:]:
            puff["age"] += time.dt
            entity = puff["entity"]
            if puff["age"] > puff["life"]:
                entity.enabled = False
                self.flying.remove(puff)
                self.resting.append(entity)
                continue
            puff["velocity"].y -= puff["weight"] * time.dt
            entity.position += puff["velocity"] * time.dt
            entity.scale = puff["size"] + puff["growth"] * puff["age"]
            entity.alpha = puff["alpha"] * (1 - puff["age"] / puff["life"])
