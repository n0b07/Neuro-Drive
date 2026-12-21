import math

from ursina import Entity

from shapes import ShapeBuilder, glass, glow, rgb, shiny, show

WHEEL_RADIUS = 0.36
WHEELS = [(-0.86, 1.36), (0.86, 1.36), (-0.86, -1.32), (0.86, -1.32)]      # (x, z), front two first
PAINTS = [shiny(205, 28, 32), shiny(28, 98, 215), shiny(245, 150, 20), shiny(120, 60, 190)]

BLACK = rgb(22, 22, 25)
GLASS = glass(38, 50, 62)
CHROME = shiny(185, 190, 198)
WHITE = shiny(238, 238, 232)

# The body from tail to nose: position, half width, bottom, side edge height, top height.
BODY = [
    (-2.20, 0.80, 0.42, 0.72, 0.84),
    (-2.05, 0.90, 0.30, 0.78, 0.93),
    (-1.32, 0.97, 0.24, 0.80, 0.95),
    (-0.40, 0.93, 0.20, 0.76, 0.91),
    (0.60, 0.93, 0.20, 0.75, 0.90),
    (1.36, 0.97, 0.24, 0.74, 0.83),
    (1.95, 0.88, 0.28, 0.62, 0.70),
    (2.20, 0.72, 0.34, 0.54, 0.60),
]


def paint_for(player_id):
    return PAINTS[(player_id - 1) % len(PAINTS)]


def build_body(shapes, paint):
    """Everything except the wheels. The front points along +z."""
    shapes.loft([[(-w * 0.9, low, z), (w * 0.9, low, z), (w, (low + side) / 2, z), (w * 0.97, side, z),
                  (w * 0.8, top, z), (-w * 0.8, top, z), (-w * 0.97, side, z), (-w, (low + side) / 2, z)]
                 for z, w, low, side, top in BODY], paint)

    # Two racing stripes that follow the top of the body, then continue over the roof.
    for x in (-0.2, 0.2):
        shapes.loft([[(x - 0.12, top - 0.05, z), (x + 0.12, top - 0.05, z), (x + 0.12, top + 0.008, z),
                      (x - 0.12, top + 0.008, z)] for z, _, _, _, top in BODY], WHITE)
        shapes.box((x, 1.365, -0.42), (0.24, 0.02, 0.98), WHITE)

    # Cabin: a glass block, a painted roof and painted pillars at the corners.
    shapes.loft([[(-w1, 0.86, z), (w1, 0.86, z), (w2, top, z), (-w2, top, z)] for z, w1, w2, top in
                 [(-1.55, 0.74, 0.70, 0.94), (-0.90, 0.80, 0.60, 1.33),
                  (0.05, 0.80, 0.60, 1.33), (0.85, 0.76, 0.72, 0.90)]], GLASS)
    shapes.loft([[(-w, 1.31, z), (w, 1.31, z), (w * 0.93, 1.37, z), (-w * 0.93, 1.37, z)]
                 for z, w in [(-0.98, 0.60), (-0.85, 0.64), (0.0, 0.64), (0.12, 0.60)]], paint)
    for side in (-1, 1):
        shapes.bar((side * 0.61, 1.33, 0.05), (side * 0.74, 0.88, 0.85), 0.07, paint)
        shapes.bar((side * 0.61, 1.33, -0.90), (side * 0.72, 0.92, -1.55), 0.10, paint)
        shapes.bar((side * 0.62, 1.33, -0.40), (side * 0.80, 0.86, -0.40), 0.08, paint)

        # Mirrors, door lines, handles and side skirts.
        shapes.box((side * 0.98, 0.98, 0.55), (0.20, 0.13, 0.12), paint)
        for z in (-0.62, 0.52):
            shapes.box((side * 0.925, 0.55, z), (0.025, 0.46, 0.02), BLACK)
        shapes.box((side * 0.93, 0.70, -0.42), (0.04, 0.03, 0.18), CHROME)
        shapes.box((side * 0.92, 0.23, 0.02), (0.10, 0.10, 1.75), BLACK)

        # Lights, front vents and exhausts.
        shapes.box((side * 0.60, 0.56, 2.10), (0.34, 0.11, 0.14), glow(255, 246, 220))
        shapes.box((side * 0.60, 0.49, 2.12), (0.36, 0.03, 0.13), rgb(255, 170, 40))
        shapes.box((side * 0.55, 0.72, -2.19), (0.40, 0.10, 0.09), glow(255, 45, 40))
        shapes.box((side * 0.30, 0.72, -2.19), (0.08, 0.10, 0.09), WHITE)
        shapes.box((side * 0.40, 0.885, 1.05), (0.22, 0.02, 0.30), BLACK)
        shapes.cylinder((side * 0.45, 0.36, -2.18), 0.065, 0.16, CHROME, axis="z")

        # Dark wheel arches, and the posts of the rear wing.
        for z in (WHEELS[0][1], WHEELS[2][1]):
            shapes.cylinder((side * 0.89, WHEEL_RADIUS + 0.04, z), 0.43, 0.18, BLACK, axis="x", sides=20)
        shapes.box((side * 0.55, 1.05, -1.98), (0.05, 0.24, 0.12), BLACK)

    shapes.box((0, 0.45, 2.17), (0.78, 0.13, 0.08), BLACK)                  # grille
    shapes.box((0, 0.45, 2.215), (0.70, 0.02, 0.01), CHROME)
    shapes.box((0, 0.26, 2.08), (1.50, 0.05, 0.36), BLACK)                  # front splitter
    shapes.box((0, 0.72, -2.16), (1.62, 0.17, 0.10), BLACK)                 # panel behind the rear lights
    shapes.box((0, 0.36, -2.12), (1.30, 0.16, 0.16), BLACK)                 # rear bumper
    shapes.box((0, 0.56, -2.21), (0.46, 0.13, 0.02), rgb(245, 205, 60))     # number plate
    shapes.box((0, 1.18, -2.02), (1.66, 0.05, 0.34), paint)                 # rear wing
    for x in (-0.84, 0.84):
        shapes.box((x, 1.18, -2.02), (0.04, 0.18, 0.40), BLACK)


def build_wheel(shapes, x, y, z):
    shapes.cylinder((x, y, z), WHEEL_RADIUS, 0.25, BLACK, axis="x", sides=20)
    shapes.cylinder((x, y, z), 0.25, 0.262, rgb(70, 72, 78), axis="x", sides=20)
    for i in range(5):
        angle = 2 * math.pi * i / 5
        for side in (-0.135, 0.135):
            shapes.bar((x + side, y, z), (x + side, y + 0.23 * math.cos(angle), z + 0.23 * math.sin(angle)),
                       0.055, CHROME)
    shapes.cylinder((x, y, z), 0.06, 0.34, CHROME, axis="x")


def build_parked_car(shapes, paint):
    build_body(shapes, paint)
    for x, z in WHEELS:
        build_wheel(shapes, x, WHEEL_RADIUS, z)


class Car(Entity):
    """A car whose wheels spin and steer."""

    def __init__(self, player_id):
        super().__init__()
        self.body = Entity(parent=self)
        self.set_paint(player_id)

        self.hubs, self.wheels = [], []     # a hub steers, the wheel inside it spins
        for x, z in WHEELS:
            shapes = ShapeBuilder()
            build_wheel(shapes, 0, 0, 0)
            hub = Entity(parent=self, position=(x, WHEEL_RADIUS, z))
            self.hubs.append(hub)
            wheel = Entity(parent=hub)
            show(wheel, shapes.build())
            self.wheels.append(wheel)

    def set_paint(self, player_id):
        shapes = ShapeBuilder()
        build_body(shapes, paint_for(player_id))
        show(self.body, shapes.build())

    def turn_wheels(self, distance, steer_degrees=0):
        for wheel in self.wheels:
            wheel.rotation_x = (wheel.rotation_x + math.degrees(distance / WHEEL_RADIUS)) % 360
        for hub in self.hubs[:2]:
            hub.rotation_y = steer_degrees
