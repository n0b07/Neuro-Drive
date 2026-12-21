import math

from car import PAINTS, build_parked_car
from shapes import glass, glow, rgb, water

ASPHALT = rgb(62, 62, 70)
LINE = rgb(236, 232, 222)
YELLOW = rgb(240, 190, 50)
RED = rgb(205, 45, 40)
CONCRETE = rgb(176, 170, 164)
DARK = rgb(45, 46, 54)
WOOD = rgb(150, 104, 62)
TRUNK = rgb(120, 86, 58)
WINDOW = glass(92, 122, 158)
LIT_WINDOW = glow(255, 206, 130)
GREENS = [rgb(66, 128, 58), rgb(82, 146, 64), rgb(54, 112, 60), rgb(104, 152, 66)]
NEON = [glow(255, 60, 150), glow(60, 230, 235), glow(255, 150, 50), glow(170, 90, 255)]
PASTELS = [rgb(250, 190, 190), rgb(170, 224, 214), rgb(252, 224, 170), rgb(196, 190, 236), rgb(250, 206, 224)]


class Props:
    """How to build every object. Where each one goes is decided in arena.py.

    place() chooses a spot, self.shapes draws there, and solid() makes that spot
    something cars crash into.
    """

    # Buildings

    def add_tower(self, x, z, turn, width, depth, height, paint):
        """A skyscraper: dark glass bands or rows of windows, with a shop floor below."""
        self.place(x, z, turn)
        self.solid(width, height, depth, paint)
        self.shapes.box((0, height / 2, 0), (width, height, depth), paint)
        self.shapes.box((0, height + 0.4, 0), (width + 0.5, 0.8, depth + 0.5), DARK)
        if height > 35:                     # tall ones get a narrower upper part
            top = height * 0.18
            self.shapes.box((0, height + top / 2, 0), (width * 0.65, top, depth * 0.65), paint)
            self.shapes.bar((0, height + top, 0), (0, height + top + 9, 0), 0.25, DARK)
            self.shapes.box((0, height + top + 9, 0), (0.6, 0.6, 0.6), glow(255, 40, 40))
        else:
            self.shapes.box((width * 0.2, height + 1.6, 0), (4, 2.2, 3), CONCRETE)
        glass_bands = self.rng.random() < 0.4
        neon = self.rng.choice(NEON)
        for face in range(4):
            wide, half = (width, depth / 2) if face % 2 == 0 else (depth, width / 2)
            self.place(x, z, turn + 90 * face)
            self.shapes.panel((0, 1.9, half + 0.06), wide - 1.5, 2.8, WINDOW)       # shop front
            self.shapes.panel((0, 1.6, half + 0.1), 2.4, 3.2, DARK)                 # door
            self.shapes.box((0, 3.7, half + 0.7), (wide - 1, 0.25, 1.4), RED if face % 2 else DARK)
            if face == 0:
                self.shapes.panel((0, 4.6, half + 0.12), wide * 0.6, 0.9, neon)     # shop sign
            columns = int((wide - 1.5) / 2.6)
            for floor in range(int((height - 7) / 3.2)):
                y = 7.4 + 3.2 * floor
                if glass_bands:
                    self.shapes.panel((0, y, half + 0.06), wide - 0.8, 2.1, WINDOW)
                for i in range(columns):
                    lit = self.rng.random() < 0.22
                    if lit or not glass_bands:
                        self.shapes.panel(((i - (columns - 1) / 2) * 2.6, y, half + 0.09), 1.6, 1.8,
                                          LIT_WINDOW if lit else WINDOW)

    def add_hotel(self, x, z, turn, paint):
        """A pastel beach hotel with rounded corners and neon lines. The front faces +z."""
        height = self.rng.choice([10, 13, 16])
        neon = self.rng.choice(NEON)
        self.place(x, z, turn)
        self.solid(16, height, 12, paint)
        self.shapes.box((0, height / 2, -0.75), (16, height, 10.5), paint)
        self.shapes.box((0, height / 2, 0), (13, height, 12), paint)
        for side in (-1, 1):
            self.shapes.cylinder((side * 6.5, height / 2, 4.5), 1.5, height, paint, sides=16)
        self.shapes.box((0, height / 2 + 2, 6), (2.2, height + 4, 0.8), LINE)       # tall centre fin
        self.shapes.panel((0, height / 2 + 3, 6.45), 0.9, height + 1, neon)
        self.shapes.box((0, 3.4, 6.8), (12, 0.3, 2), LINE)                          # canopy
        self.shapes.box((0, 3.4, 7.82), (12, 0.14, 0.06), neon)
        self.shapes.panel((0, 1.6, 6.05), 3, 3, DARK)
        for floor in range(int((height - 2) / 3)):
            y = 2 + 3 * floor
            self.shapes.box((0, y + 2.2, 6.05), (12.6, 0.12, 0.12), neon)
            for wx in (-5.2, -3, 3, 5.2):
                lit = self.rng.random() < 0.4
                self.shapes.panel((wx, y, 6.06), 1.5, 1.7, LIT_WINDOW if lit else WINDOW)

    def add_villa(self, x, z, turn):
        """A white house in the hills with a flat roof and a pool. The front faces +z."""
        self.place(x, z, turn)
        spot = self.shapes.to_world((0, 0, 10))
        self.solid(13, 6.5, 9, LINE)
        self.shapes.box((0, 1.7, 0), (13, 3.4, 9), LINE)
        self.shapes.box((-2, 5, -0.8), (8, 3.2, 7), rgb(226, 214, 200))
        self.shapes.box((0, 3.5, 0.6), (14, 0.3, 10.6), DARK)
        self.shapes.box((-2, 6.7, -0.4), (9, 0.3, 8.4), DARK)
        self.shapes.panel((-2.4, 1.7, 4.56), 6, 2.6, LIT_WINDOW)
        self.shapes.panel((3.6, 1.5, 4.56), 1.6, 2.8, WOOD)
        self.shapes.panel((-2, 5.1, 2.76), 6, 2, WINDOW)
        self.place(spot[0], spot[2], turn)
        self.solid(8, 0.5, 4, rgb(70, 190, 225))
        self.shapes.box((0, 0.1, 0), (9, 0.2, 5), CONCRETE)
        self.shapes.box((0, 0.15, 0), (8, 0.2, 4), water(70, 200, 230))

    def add_house(self, x, z, turn, paint):
        self.place(x, z, turn)
        self.solid(11, 8, 9, paint)
        roof = rgb(150, 70, 56)
        self.shapes.box((0, 2.5, 0), (11, 5, 9), paint)
        self.shapes.loft([[(end, 4.9, -5.2), (end, 4.9, 5.2), (end, 8, 0.1), (end, 8, -0.1)]
                          for end in (-6, 6)], roof)
        self.shapes.box((3, 7.6, -1.8), (1, 2.6, 1), rgb(128, 84, 70))      # chimney
        self.shapes.box((0, 1.2, 4.5), (1.3, 2.4, 0.15), WOOD)              # door
        self.shapes.box((0, 0.1, 5.2), (2.2, 0.2, 1.4), CONCRETE)           # doorstep
        for side in (-1, 1):
            for wx in (-3.4, 3.4):
                self.shapes.box((wx, 2.7, side * 4.5), (2, 1.6, 0.1), LINE)
                self.shapes.box((wx, 2.7, side * 4.52), (1.7, 1.3, 0.12), WINDOW)
                self.shapes.box((wx, 2.7, side * 4.54), (0.08, 1.3, 0.14), LINE)
            self.shapes.box((side * 5.5, 2.7, 0), (0.12, 1.4, 2), WINDOW)

    def add_planter(self, x, z, turn=0):
        self.place(x, z, turn)
        self.solid(3, 1, 3, GREENS[0])
        self.shapes.box((0, 0.4, 0), (3, 0.8, 3), CONCRETE)
        self.shapes.box((0, 0.95, 0), (2.6, 0.5, 2.6), GREENS[1])

    def add_petrol_station(self, x, z, turn):
        self.place(x, z, turn)
        self.shapes.floor(-11, -9, 11, 9, 0.02, ASPHALT)
        self.shapes.box((0, 5, 2), (16, 0.7, 9), LINE)
        self.shapes.box((0, 5, 2), (16.1, 0.25, 9.1), NEON[2])
        spots = [self.shapes.to_world((dx, 0, dz)) for dx, dz in ((-5, 2), (5, 2), (0, -6.5))]
        for spot in spots[:2]:
            self.place(spot[0], spot[2], turn)
            self.solid(1.4, 5, 3, RED)
            self.shapes.box((0, 2.5, 0), (0.5, 5, 0.5), CONCRETE)
            for dz in (-0.9, 0.9):
                self.shapes.box((0, 0.9, dz), (0.8, 1.8, 0.7), RED)
                self.shapes.box((0, 1.3, dz), (0.84, 0.5, 0.5), LIT_WINDOW)
        self.place(spots[2][0], spots[2][2], turn)
        self.solid(12, 3.6, 4, LINE)
        self.shapes.box((0, 1.8, 0), (12, 3.6, 4), LINE)
        self.shapes.panel((0, 1.5, 2.05), 10, 2.2, LIT_WINDOW)
        self.shapes.panel((0, 3.1, 2.06), 11, 0.6, NEON[2])

    def add_billboard(self, x, z, turn):
        neon = self.rng.sample(NEON, 2)
        self.place(x, z, turn)
        self.solid(1.2, 6, 1.2, DARK)
        self.shapes.cylinder((0, 4, 0), 0.45, 8, DARK)
        self.shapes.box((0, 10, 0), (12, 5, 0.6), DARK)
        for face in (0, 180):
            self.place(x, z, turn + face)
            self.shapes.panel((0, 10, 0.35), 11.4, 4.4, neon[0])
            self.shapes.panel((-2.6, 10, 0.4), 4.6, 3, LINE)
            self.shapes.panel((3, 10.8, 0.4), 4.2, 0.8, neon[1])
            self.shapes.panel((3, 9.3, 0.4), 4.2, 0.5, LINE)

    # Beach

    def add_palm(self, x, z):
        height = self.rng.uniform(6.5, 9.5)
        lean = self.rng.uniform(0.3, 1.3)
        self.place(x, z, self.rng.uniform(0, 360))
        self.solid(0.7, 5, 0.7, GREENS[1])
        curve = [(lean * (i / 5) ** 2, height * i / 5) for i in range(6)]
        self.shapes.loft([[(cx + r * math.cos(math.tau * k / 6), cy, r * math.sin(math.tau * k / 6)) for k in range(6)]
                          for (cx, cy), r in zip(curve, (0.34, 0.27, 0.24, 0.21, 0.19, 0.17))], TRUNK)
        green = self.rng.choice(GREENS)
        for k in range(9):                  # leaves arch out and hang down
            angle = math.tau * k / 9
            c, s = math.cos(angle), math.sin(angle)
            leaf = []
            for out, up, half in ((0, 0, 0.12), (1.2, 0.55, 0.42), (2.4, 0.25, 0.36), (3.4, -0.75, 0.05)):
                px, pz = lean + out * c, out * s
                leaf.append([(px - half * s, height + up - 0.12, pz + half * c), (px, height + up + 0.06, pz),
                             (px + half * s, height + up - 0.12, pz - half * c)])
            self.shapes.loft(leaf, green)

    def add_umbrella(self, x, z):
        paint = self.rng.choice(PASTELS + [RED, YELLOW])
        self.place(x, z, self.rng.uniform(0, 360))
        self.solid(0.6, 2, 0.6, paint)
        self.shapes.cylinder((0, 1.1, 0), 0.05, 2.2, LINE, sides=6)
        self.shapes.cylinder((0, 2.3, 0), 1.7, 0.6, paint, end_radius=0.05, sides=10)
        for dx in (-1.3, 1.3):
            self.shapes.box((dx, 0.12, 0), (0.8, 0.08, 2), self.rng.choice(PASTELS))

    def add_lifeguard_tower(self, x, z, turn):
        paint = self.rng.choice(PASTELS)
        self.place(x, z, turn)
        self.solid(3.4, 4, 3.4, paint)
        for dx in (-1.4, 1.4):
            for dz in (-1.4, 1.4):
                self.shapes.bar((dx, 0, dz), (dx, 2, dz), 0.18, WOOD)
        self.shapes.box((0, 2, 0), (4, 0.2, 4), WOOD)
        self.shapes.box((0, 3.1, -0.4), (2.8, 2.2, 2.4), paint)
        self.shapes.panel((0, 3.2, 0.85), 1.8, 1, WINDOW)
        self.shapes.box((0, 4.35, -0.2), (3.8, 0.2, 3.6), NEON[0])

    def add_ferris_wheel(self, x, z, turn):
        self.place(x, z, turn)
        self.solid(6, 5, 8, NEON[0])
        middle, radius = 14, 11.5
        for dz in (-1.6, 1.6):
            for dx in (-6, 6):
                self.shapes.bar((dx, 0, dz * 1.6), (0, middle, dz), 0.5, LINE)
            for k in range(24):
                a, b = math.tau * k / 24, math.tau * (k + 1) / 24
                start = (radius * math.cos(a), middle + radius * math.sin(a), dz * 0.6)
                end = (radius * math.cos(b), middle + radius * math.sin(b), dz * 0.6)
                self.shapes.bar(start, end, 0.28, NEON[k % 2])
                if k % 2 == 0:
                    self.shapes.bar((0, middle, dz * 0.6), start, 0.12, LINE)
        self.shapes.cylinder((0, middle, 0), 0.9, 4, NEON[2], axis="z")
        for k in range(12):
            a = math.tau * k / 12
            self.shapes.box((radius * math.cos(a), middle + radius * math.sin(a) - 1.1, 0), (1.6, 1.5, 1.5), PASTELS[k % 5])

    def add_boat(self, x, z, turn, size=1.0):
        self.place(x, z, turn)
        self.shapes.loft([[(-w * size, 0.9 * size, d * size), (w * size, 0.9 * size, d * size), (0, -0.4, d * size)]
                          for d, w in ((-4, 1.3), (1, 1.4), (3.2, 0.9), (4.8, 0.05))], LINE)
        self.shapes.box((0, 1.3 * size, -0.8 * size), (1.6 * size, 0.9 * size, 2.4 * size), WINDOW)
        self.shapes.box((0, 1.85 * size, -0.8 * size), (1.8 * size, 0.14 * size, 2.7 * size), LINE)

    # Docks and airport

    def add_ship(self, x, z, turn):
        """A container ship. The bow points along +z."""
        hull = rgb(150, 44, 40)
        self.place(x, z, turn)
        self.shapes.loft([[(-w, 5, d), (w, 5, d), (w * 0.8, -1, d), (-w * 0.8, -1, d)]
                          for d, w in ((-26, 6), (-22, 7), (16, 7), (24, 4), (29, 0.3))], hull)
        self.shapes.box((0, 5.2, -3), (13, 0.4, 44), DARK)
        self.shapes.box((0, 9.5, -21), (11, 9, 6), LINE)
        self.shapes.panel((0, 12.4, -17.95), 10, 1.4, LIT_WINDOW)
        self.shapes.cylinder((0, 16, -22), 1.2, 4, hull)
        for row in range(5):
            for column in (-4, -1.3, 1.4, 4.1):
                for level in range(self.rng.randint(1, 3)):
                    paint = self.rng.choice([rgb(196, 78, 50), rgb(48, 104, 148), rgb(64, 132, 88), YELLOW])
                    self.shapes.box((column, 6.7 + 2.6 * level, -11 + 6.6 * row), (2.4, 2.5, 6.2), paint)

    def add_dock_crane(self, x, z, turn):
        """A tall crane whose arm reaches out along +z."""
        orange = rgb(236, 120, 34)
        self.place(x, z, turn)
        self.solid(10, 6, 7, orange)
        for dx in (-4.5, 4.5):
            for dz in (-3, 3):
                self.shapes.bar((dx, 0, dz), (dx, 22, dz), 0.8, orange)
            self.shapes.bar((dx, 3, -3), (dx, 20, 3), 0.4, orange)
        for y in (10, 22):
            self.shapes.box((0, y, 0), (10, 0.8, 7), orange)
        self.shapes.box((0, 23.5, 8), (1.6, 1.4, 44), orange)
        self.shapes.bar((0, 30, 0), (0, 24, 26), 0.25, DARK)
        self.shapes.bar((0, 22, 0), (0, 30, 0), 0.7, orange)
        self.shapes.bar((0, 23, 20), (0, 14, 20), 0.12, DARK)
        self.shapes.box((0, 13, 20), (2.4, 2, 6), rgb(48, 104, 148))

    def add_container(self, base, paint):
        self.shapes.box((0, base + 1.3, 0), (2.4, 2.5, 8.9), paint)
        for i in range(15):                                                 # ribs on the sides
            for side in (-1, 1):
                self.shapes.box((side * 1.22, base + 1.3, -4.2 + 0.6 * i), (0.08, 2.3, 0.22), paint)
        self.shapes.box((0, base + 1.3, 4.46), (0.05, 2.3, 0.05), DARK)     # door gap and bolts
        for dx in (-0.7, -0.35, 0.35, 0.7):
            self.shapes.box((dx, base + 1.3, 4.48), (0.06, 2.2, 0.06), CONCRETE)

    def add_crate(self, x, z):
        self.place(x, z, self.rng.uniform(0, 90))
        self.solid(2, 2, 2, WOOD)
        self.shapes.box((0, 1, 0), (1.9, 1.9, 1.9), WOOD)
        beam = rgb(118, 80, 46)
        for a in (-0.92, 0.92):
            for b in (-0.92, 0.92):
                self.shapes.box((a, 1, b), (0.2, 2, 0.2), beam)
                self.shapes.box((a, 1 + b, 0), (0.2, 0.2, 2), beam)
                self.shapes.box((0, 1 + b, a), (2, 0.2, 0.2), beam)

    def add_plane(self, x, z, turn, paint):
        """A passenger jet with its nose along +z."""
        self.place(x, z, turn)
        self.solid(5, 5, 26, LINE)
        rings = []
        for d, r, y in ((-14, 0.3, 4.2), (-9, 1.4, 3.6), (-5, 1.9, 3.2), (8, 1.9, 3.2), (11.5, 1.5, 3), (13.5, 0.4, 2.8)):
            rings.append([(r * math.cos(math.tau * k / 14), y + r * math.sin(math.tau * k / 14), d) for k in range(14)])
        self.shapes.loft(rings, LINE)
        self.shapes.box((0, 3.5, 0.5), (3.86, 0.35, 17), paint)
        for side in (-1, 1):                # wings, tail wings, engines, windows, wheels
            self.shapes.loft([[(side * px, py, d1), (side * px, py + 0.25, d1), (side * px, py + 0.25, d2), (side * px, py, d2)]
                              for px, py, d1, d2 in ((1.2, 2.3, -2.5, 3.5), (13, 3, -5, -3))], CONCRETE)
            self.shapes.loft([[(side * px, 4.2, d1), (side * px, 4.35, d1), (side * px, 4.35, d2), (side * px, 4.2, d2)]
                              for px, d1, d2 in ((0.3, -13, -10), (4.6, -14, -12.6))], CONCRETE)
            self.shapes.cylinder((side * 4.6, 1.7, 1.2), 0.75, 3, paint, axis="z")
            for k in range(12):
                self.shapes.box((side * 1.86, 3.75, -5 + 1.1 * k), (0.1, 0.4, 0.4), LIT_WINDOW)
            self.shapes.cylinder((side * 1.5, 0.5, -1), 0.5, 0.5, DARK, axis="x")
        self.shapes.loft([[(-0.12, y, d1), (0.12, y, d1), (0.12, y, d2), (-0.12, y, d2)]
                          for y, d1, d2 in ((4.2, -14, -9.5), (8.6, -15.5, -13))], paint)
        self.shapes.cylinder((0, 0.5, 9), 0.5, 0.5, DARK, axis="x")

    def add_hangar(self, x, z, turn):
        self.place(x, z, turn)
        self.solid(20, 9, 16, CONCRETE)
        arch = [(10 * math.cos(math.pi * k / 10), 8.5 * math.sin(math.pi * k / 10)) for k in range(11)]
        self.shapes.loft([[(ax, ay, d) for ax, ay in arch] for d in (-8, 8)], rgb(150, 160, 172))
        self.shapes.panel((0, 2.9, 8.05), 13, 5.6, DARK)
        for dx in (-3.2, 0, 3.2):
            self.shapes.panel((dx, 2.9, 8.1), 0.15, 5.6, CONCRETE)

    def add_control_tower(self, x, z):
        self.place(x, z)
        self.solid(5, 20, 5, LINE)
        self.shapes.cylinder((0, 10, 0), 2, 20, LINE, end_radius=1.5)
        self.shapes.cylinder((0, 21.5, 0), 2.4, 3, LIT_WINDOW, end_radius=3.6, sides=10)
        self.shapes.cylinder((0, 23.3, 0), 3.9, 0.6, DARK, sides=10)
        self.shapes.bar((0, 23.5, 0), (0, 29, 0), 0.2, DARK)
        self.shapes.box((0, 29, 0), (0.6, 0.6, 0.6), glow(255, 40, 40))

    # Trees and street objects

    def add_tree(self, x, z):
        size = self.rng.uniform(0.85, 1.3)
        green = self.rng.choice(GREENS)
        self.place(x, z, self.rng.uniform(0, 360))
        self.solid(0.9, 5, 0.9, green)
        if self.rng.random() < 0.45:        # pine
            self.shapes.cylinder((0, 0.7, 0), 0.25, 1.4, TRUNK, sides=8)
            for level in range(4):
                self.shapes.cylinder((0, (1.9 + 1.25 * level) * size, 0), (2.1 - 0.45 * level) * size,
                                     1.9 * size, green, end_radius=0.15 * size, sides=9)
        else:                               # round tree made of a few leafy lumps
            self.shapes.cylinder((0, 1.4, 0), 0.32, 2.8, TRUNK, end_radius=0.2, sides=8)
            for dx, dy, dz, r in ((0, 4.4, 0, 1.9), (1.1, 3.6, 0.4, 1.3), (-0.9, 3.7, 0.8, 1.3), (0.1, 3.5, -1.2, 1.3)):
                self.add_ball(dx * size, dy * size, dz * size, r * size, green)

    def add_ball(self, x, y, z, radius, paint):
        rings = []
        for i in range(6):
            angle = math.pi * (0.04 + 0.92 * i / 5)
            r, h = radius * math.sin(angle), -radius * math.cos(angle)
            rings.append([(x + r * math.cos(math.tau * k / 8), y + h, z + r * math.sin(math.tau * k / 8))
                          for k in range(8)])
        self.shapes.loft(rings, paint)

    def add_lamp(self, x, z, turn):
        self.place(x, z, turn)              # the arm points along +z, over the road
        self.solid(0.4, 6, 0.4, LINE)
        self.shapes.cylinder((0, 0.25, 0), 0.25, 0.5, DARK, sides=8)
        self.shapes.cylinder((0, 3.2, 0), 0.1, 6.4, DARK, end_radius=0.07, sides=8)
        self.shapes.bar((0, 6.35, 0), (0, 6.6, 2), 0.1, DARK)
        self.shapes.box((0, 6.58, 2.2), (0.35, 0.14, 0.9), DARK)
        self.shapes.box((0, 6.49, 2.2), (0.27, 0.06, 0.75), LIT_WINDOW)

    def add_barrier(self, x, z, turn):
        self.place(x, z, turn)
        self.solid(5, 1.2, 0.8, RED)
        for i in range(5):
            paint = RED if i % 2 == 0 else LINE
            self.shapes.loft([[(-2.5 + i + end, 0, -0.4), (-2.5 + i + end, 0, 0.4), (-2.5 + i + end, 0.35, 0.3),
                               (-2.5 + i + end, 1.1, 0.14), (-2.5 + i + end, 1.1, -0.14),
                               (-2.5 + i + end, 0.35, -0.3)] for end in (0, 1)], paint)

    def add_barrels(self, x, z):
        self.place(x, z, self.rng.uniform(0, 90))
        self.solid(2, 1.2, 2, YELLOW)
        for dx, dz in ((-0.5, -0.5), (0.55, -0.4), (0, 0.55)):
            self.shapes.cylinder((dx, 0.6, dz), 0.42, 1.2, rgb(236, 120, 34))
            for y in (0.35, 0.85):
                self.shapes.cylinder((dx, y, dz), 0.435, 0.16, LINE)

    def add_cone(self, x, z):
        self.place(x, z)
        self.solid(0.6, 0.8, 0.6, rgb(255, 130, 40))
        self.shapes.box((0, 0.05, 0), (0.62, 0.08, 0.62), DARK)
        self.shapes.cylinder((0, 0.45, 0), 0.24, 0.75, rgb(250, 105, 30), end_radius=0.05)
        self.shapes.cylinder((0, 0.48, 0), 0.19, 0.18, LINE, end_radius=0.15)

    def add_traffic_light(self, x, z, turn):
        """The arm points along +z."""
        self.place(x, z, turn)
        self.solid(0.4, 5, 0.4, DARK)
        self.shapes.cylinder((0, 2.9, 0), 0.12, 5.8, DARK, sides=8)
        self.shapes.bar((0, 5.7, 0), (0, 5.7, 5), 0.14, DARK)
        for d in (2.6, 4.8):
            self.shapes.box((0, 5.3, d), (0.45, 1.3, 0.45), DARK)
            for side in (-1, 1):
                for dy, paint in ((0.4, glow(255, 50, 40)), (0, rgb(90, 70, 20)), (-0.4, rgb(20, 80, 40))):
                    self.shapes.box((side * 0.23, 5.3 + dy, d), (0.06, 0.26, 0.26), paint)

    def add_median(self, x, z, turn):
        """A concrete divider down the middle of the highway."""
        self.place(x, z, turn)
        self.solid(0.7, 1, 6, CONCRETE)
        self.shapes.loft([[(-0.35, 0, d), (0.35, 0, d), (0.15, 0.95, d), (-0.15, 0.95, d)] for d in (-3, 3)], CONCRETE)
        self.shapes.box((0, 0.98, 0), (0.12, 0.08, 0.3), glow(255, 170, 40))

    def add_road_sign(self, x, z, turn, half):
        """A green sign on a frame across the whole highway."""
        self.place(x, z, turn)
        ends = [self.shapes.to_world((side * (half + 1.6), 0, 0)) for side in (-1, 1)]
        self.shapes.box((0, 8.2, 0), (2 * half + 3.6, 0.5, 0.5), CONCRETE)
        for face in (0, 180):
            self.place(x, z, turn + face)
            self.shapes.box((-5.5, 7.6, 0.4), (8, 3, 0.2), rgb(24, 108, 72))
            self.shapes.panel((-5.5, 8.2, 0.55), 6, 0.5, LINE)
            self.shapes.panel((-5.5, 7.3, 0.55), 4, 0.5, LINE)
        for end in ends:
            self.place(end[0], end[2], turn)
            self.solid(0.6, 5, 0.6, CONCRETE)
            self.shapes.box((0, 4.2, 0), (0.5, 8.4, 0.5), CONCRETE)

    def add_tunnel(self, x, z, turn, half):
        """A closed tunnel entrance where the highway leaves the map. Faces +z."""
        self.place(x, z, turn)
        self.shapes.box((0, 5.5, -2), (2 * half + 10, 11, 4), CONCRETE)
        self.shapes.panel((0, 3.6, 0.05), 2 * half, 7.2, rgb(12, 12, 16))
        self.shapes.box((0, 7.5, 0.1), (2 * half + 1, 0.4, 0.3), NEON[2])
        self.shapes.panel((0, 9.3, 0.06), 12, 1.6, rgb(24, 108, 72))

    def add_street_car(self, x, z, turn):
        """A car parked at the side of the road."""
        paint = self.rng.choice(PAINTS)
        self.place(x, z, turn)
        self.solid(1.95, 1.4, 4.4, paint)
        build_parked_car(self.shapes, paint)
