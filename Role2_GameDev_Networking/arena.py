import math
import random

import numpy as np
from ursina import BoxCollider, Entity

from props import ASPHALT, CONCRETE, LINE, PASTELS, RED, YELLOW, Props
from roads import Road
from shapes import ShapeBuilder, glow, rgb, sun_shader

ARENA = 200             # metres from the middle to the edge of the map
TILE = 8                # size of one square of ground
BEACH = 38              # width of the beach
PIER = -60              # z of the pier

# Roads as lists of (x, z) corners. roads.py rounds them unless straight is set.
COAST_ROAD = [(70, -160), (40, -184), (8, -176), (-24, -172), (-66, -184), (-104, -156), (-106, -95), (-92, -35),
              (-108, 35), (-98, 95), (-74, 148), (-20, 172), (40, 162), (70, 128), (46, 94), (2, 130), (-54, 142),
              (-54, 94), (14, 108), (8, 70)]
HIGHWAY = [(70, -200), (70, -30), (94, 60), (94, 200)]
STREETS = [[(-105, -110), (70, -110)], [(-97, -50), (70, -50)], [(-102, 10), (77, 10)], [(-103, 70), (93, 70)],
           [(-50, -110), (-50, 70)], [(8, -176), (8, 70)], [(8, -50), (70, -110)],
           [(70, -90), (172, -90)], [(70, -150), (130, -150)], [(130, -150), (130, -90)]]
LANES = [[(62, 138), (76, 150), (94, 146)], [(80, 10), (110, 0), (135, 20), (165, 10)],
         [(172, -90), (182, -60), (160, -40), (165, -10)], [(165, 168), (140, 188), (118, 160), (94, 170)]]
RUNWAY = [(165, -10), (165, 172)]

# 3 x 5 dots per letter, for the sign on the hill.
LETTERS = {"N": "101 111 111 111 101", "E": "111 100 110 100 111", "U": "101 101 101 101 111", "R": "110 101 110 101 101",
           "O": "111 101 101 101 111", "D": "110 101 101 101 110", "I": "111 010 010 010 111", "V": "101 101 101 101 010"}


class Arena(Props, Entity):
    """The whole map: a beach, a city, hills, docks and an airport.

    What you see is a few big meshes; what you hit is a list of invisible boxes.
    The random numbers use a fixed seed, so every player gets the same map
    without it being sent over the network.
    """

    def __init__(self):
        super().__init__()
        self.shapes = ShapeBuilder(tile=100)
        self.rng = random.Random(4)
        self.obstacles = Entity()       # parent of every collision box
        self.buildings = Entity(parent=self.obstacles)      # the ones big enough to block the camera
        self.map_shapes = []            # (corners, colour), drawn on the minimap
        self.taken = []                 # corners of everything solid, to avoid overlaps

        self.coast = Road(COAST_ROAD)
        self.highway = Road(HIGHWAY, half=11)
        self.runway = Road(RUNWAY, half=14, straight=True)
        self.streets = [Road(corners, straight=True) for corners in STREETS]
        self.lanes = [Road(corners) for corners in LANES]
        self.roads = [self.coast, self.highway, self.runway] + self.streets + self.lanes
        # All road points in one table, so "how far is the nearest road" is one calculation.
        self.road_points = np.vstack([road.points for road in self.roads])
        self.road_half = np.concatenate([np.full(len(road.points), road.half) for road in self.roads])
        self.road_number = np.concatenate([np.full(len(road.points), n) for n, road in enumerate(self.roads)])

        # The part of the coast road that runs along the beach, from south to north.
        first, last = self.nearest_point(self.coast, -66, -181), self.nearest_point(self.coast, -20, 170)
        self.beach_road = range(first, last)
        self.shore_z = self.coast.points[first:last, 1]
        self.shore_x = self.coast.points[first:last, 0]
        start = self.nearest_point(self.coast, -95, -25)
        self.starts = [self.coast.spot(i, side) for i in (start, start - 4) for side in (3.5, -3.5)]

        self.add_ground()
        self.add_roads()
        self.add_edges()
        self.add_beach()
        self.add_docks()
        self.add_airport()
        self.add_hills()
        self.add_city()
        self.add_street_furniture()
        self.add_trees()

        for mesh in self.shapes.build():
            Entity(parent=self, model=mesh, shader=sun_shader)

    # Helpers

    def place(self, x, z, turn=0):
        self.shapes.move_to(x, z, turn)

    def footprint(self, x, z, turn, width, depth):
        """The four corners of a turned rectangle."""
        sin, cos = math.sin(math.radians(turn)), math.cos(math.radians(turn))
        return [(x + a * width / 2 * cos + b * depth / 2 * sin, z - a * width / 2 * sin + b * depth / 2 * cos)
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]

    def solid(self, width, height, depth, map_color):
        """Make the spot chosen with place() something cars crash into."""
        s = self.shapes
        parent = self.buildings if height > 2 and width > 2 else self.obstacles
        box = Entity(parent=parent, position=(s.x, 0, s.z), rotation_y=s.turn)
        box.collider = BoxCollider(box, center=(0, height / 2, 0), size=(width, height, depth))
        self.map_shapes.append((self.footprint(s.x, s.z, s.turn, max(width, 2), max(depth, 2)), map_color))
        self.taken.append(self.footprint(s.x, s.z, s.turn, width, depth))

    def nearest_point(self, road, x, z):
        """The number of the road point closest to (x, z)."""
        return int(np.hypot(road.points[:, 0] - x, road.points[:, 1] - z).argmin())

    def road_gap(self, x, z, ignore=None):
        """Metres from (x, z) to the edge of the nearest road. Negative means on the road."""
        gaps = np.hypot(self.road_points[:, 0] - x, self.road_points[:, 1] - z) - self.road_half
        if ignore is not None:
            gaps = gaps[self.road_number != self.roads.index(ignore)]
        return gaps.min()

    def is_free(self, x, z, gap):
        """Is there nothing solid within about `gap` metres?"""
        square = self.footprint(x, z, 0, 2 * gap, 2 * gap)
        return not any(overlap(square, other) for other in self.taken)

    def fits(self, x, z, turn, width, depth, gap=5, road_gap=3):
        """Would a box here stay off the roads and at least `gap` metres from everything else?"""
        corners = self.footprint(x, z, turn, width, depth)
        middles = [((ax + bx) / 2, (az + bz) / 2) for (ax, az), (bx, bz) in zip(corners, corners[1:] + corners[:1])]
        for px, pz in [(x, z)] + corners + middles:
            if self.road_gap(px, pz) < road_gap or self.in_water(px, pz) or max(px, pz, -pz) > ARENA - 4:
                return False
        bigger = self.footprint(x, z, turn, width + 2 * gap, depth + 2 * gap)
        return not any(overlap(bigger, other) for other in self.taken)

    def road_x(self, z):
        """Where the beach road is at this z."""
        return float(np.interp(z, self.shore_z, self.shore_x))

    def shore(self, z):
        """Where the sea starts at this z."""
        return self.road_x(z) - BEACH - 5 * math.sin(z / 22)

    def in_water(self, x, z):
        if abs(z - PIER) < 7 and x > self.road_x(PIER) - 104:
            return False                # on the pier
        return x < self.shore(z) or (x > 142 and z < -168)

    def district(self, x, z):
        if x > self.highway.points[self.nearest_point(self.highway, x, z), 0]:
            return "docks" if z < -56 else "airport"
        return "city" if -110 < z < 70 else "hills"

    # Ground, roads and edges

    def add_ground(self):
        for i in range(-ARENA // TILE, ARENA // TILE):
            for j in range(-ARENA // TILE, ARENA // TILE):
                x, z = (i + 0.5) * TILE, (j + 0.5) * TILE
                if x < self.road_x(z) - 12 or self.in_water(x, z):
                    continue
                shade = self.rng.randint(-3, 3)
                place = self.district(x, z)
                if place == "city":
                    paint = rgb(*[150 + shade + 4 * ((i + j) % 2)] * 3)
                elif place == "docks":
                    paint = rgb(134 + shade, 126 + shade, 118 + shade)
                else:
                    paint = rgb(112 + 2 * shade, 146 + 2 * shade, 78 + 2 * shade)
                self.shapes.floor(i * TILE, j * TILE, (i + 1) * TILE, (j + 1) * TILE, 0, paint)

        # Sea, sand and a line of foam, in slices that follow the shore.
        sea, sand, grass = rgb(44, 116, 150), rgb(236, 208, 160), rgb(104, 136, 74)
        for z in range(-ARENA, ARENA, 5):
            (a, road_a), (b, road_b) = [(self.shore(k), self.road_x(k)) for k in (z, z + 5)]
            for left_a, right_a, left_b, right_b, height, paint in (
                    (-600, a, -600, b, -0.12, sea),
                    (a, road_a, b, road_b, 0.01, sand),
                    (a, a + 5, b, b + 5, 0.013, rgb(206, 176, 132)),
                    (a - 1.5, a + 0.8, b - 1.5, b + 0.8, 0.016, LINE)):
                corners = [(left_a, height, z), (right_a, height, z), (right_b, height, z + 5), (left_b, height, z + 5)]
                self.shapes.polygon(corners, paint, (left_a, -5, z))
                if height < 0.012:
                    self.map_shapes.append(([(max(x, -ARENA), k) for x, _, k in corners], paint))
        for x1, z1, x2, z2, paint in ((142, -ARENA, ARENA, -168, sea), (-600, -600, 600, -ARENA, sea),
                                      (ARENA, -ARENA, 600, -168, sea), (-600, ARENA, 600, 600, grass),
                                      (ARENA, -168, 600, ARENA, grass)):
            self.shapes.floor(x1, z1, x2, z2, -0.1, paint)
        self.map_shapes.append(([(142, -ARENA), (ARENA, -ARENA), (ARENA, -168), (142, -168)], sea))
        for _ in range(500):                # small waves
            z = self.rng.uniform(-ARENA, ARENA)
            x = self.shore(z) - self.rng.uniform(6, 150)
            self.shapes.floor(x, z, x + 0.35, z + self.rng.uniform(2, 6), -0.08, rgb(120, 176, 192))

    def strip(self, road, i, left, right, height, paint):
        """One piece of road surface, from offset left to offset right of the centre line."""
        corners = [(x, height, z) for x, z, _ in (road.spot(i, left), road.spot(i, right),
                                                  road.spot(i + 1, right), road.spot(i + 1, left))]
        x, _, z = corners[0]
        self.shapes.polygon(corners, paint, (x, height - 1, z))
        return [(x, z) for x, _, z in corners]

    def add_roads(self):
        self.place(0, 0)
        for road in self.roads:
            half = road.half
            for i in range(road.pieces):
                corners = self.strip(road, i, -half, half, 0.03, ASPHALT)
                self.map_shapes.append((corners, rgb(150, 146, 156)))

                if road is self.runway:
                    if i % 6 < 3:
                        self.strip(road, i, -0.4, 0.4, 0.05, LINE)
                    for side in (-1, 1):
                        self.strip(road, i, side * 12.8, side * 13.2, 0.05, LINE)
                        if i % 5 == 0:
                            x, z, _ = road.spot(i, side * 13.6)
                            self.shapes.box((x, 0.1, z), (0.3, 0.2, 0.3), glow(90, 200, 255))
                    continue

                # Leave the markings out where this road runs into another one.
                x, z, _ = road.spot(i)
                clear = self.road_gap(x, z, ignore=road) > 1
                if road is self.highway:
                    for side in (-5.4, 5.4):
                        if clear and i % 4 < 2:
                            self.strip(road, i, side - 0.1, side + 0.1, 0.05, LINE)
                elif clear and i % 3 != 2:
                    self.strip(road, i, -0.12, 0.12, 0.05, YELLOW)
                for side in (-1, 1):
                    points = [road.spot(k, side * (half + out)) for k in (i, i + 1) for out in (0.4, 2.4)]
                    if any(self.road_gap(x, z, ignore=road) < 0.3 for x, z, _ in points):
                        continue
                    self.strip(road, i, side * (half - 0.6), side * (half - 0.4), 0.05, LINE)
                    self.strip(road, i, side * half, side * (half + 2.4), 0.04, CONCRETE)
                    self.strip(road, i, side * half, side * (half + 0.25), 0.06, LINE)

    def add_edges(self):
        """Walls where the land ends. The sea needs none: driving into it sinks the car."""
        for x, z, turn, length in ((ARENA, 16, 90, 368), (71, ARENA, 0, 258), (42, -ARENA, 0, 200)):
            self.place(x, z, turn)
            self.solid(length, 2, 1, CONCRETE)
            self.shapes.box((0, 0.7, 0), (length, 1.4, 0.8), CONCRETE)
            self.shapes.box((0, 1.6, 0), (length, 0.12, 0.3), glow(255, 90, 160))
        self.add_tunnel(70, -198.5, 0, self.highway.half)
        self.add_tunnel(94, 198.5, 180, self.highway.half)

        # Hills beyond the map, with the sign on the closest one.
        for i in range(26):
            angle = math.radians(-25 + 5.6 * i)
            height = self.rng.uniform(30, 75)
            distance = self.rng.uniform(380, 480)
            self.place(distance * math.cos(angle), distance * math.sin(angle), self.rng.uniform(0, 60))
            self.shapes.cylinder((0, height / 2 - 1, 0), height * 1.8, height, rgb(120, 110, 104),
                                 end_radius=height * 0.15, sides=7)
        self.place(10, 262)
        self.shapes.loft([[(-w, y, -d), (w, y, -d), (w, y, d), (-w, y, d)]
                          for y, w, d in ((-1, 120, 45), (22, 85, 14), (30, 60, 5))], rgb(112, 124, 80))
        word = "NEURODRIVE"
        for n, letter in enumerate(word):
            for row, dots in enumerate(LETTERS[letter].split()):
                for column, dot in enumerate(dots):
                    if dot == "1":
                        x = 10 + (n - (len(word) - 1) / 2) * 9 + (column - 1) * 2.2
                        self.place(x, 240)
                        self.shapes.box((0, 32 - 2.2 * row, 0), (2.2, 2.2, 0.8), glow(250, 244, 236))

    # Districts

    def add_beach(self):
        # The pier, with a ferris wheel at the end.
        planks = rgb(168, 122, 82)
        left, right = self.road_x(PIER) - 104, self.road_x(PIER) - 7
        self.place(0, PIER)
        self.shapes.floor(left, -7, right, 7, 0.05, planks)
        for i in range(int((right - left) / 2)):
            self.shapes.floor(left + 2 * i, -7, left + 2 * i + 0.12, 7, 0.06, rgb(120, 84, 56))
        self.map_shapes.append((self.footprint((left + right) / 2, PIER, 0, right - left, 14), planks))
        middle, length = (left + self.shore(PIER)) / 2, self.shore(PIER) - left
        for side in (-1, 1):
            self.place(middle, PIER + side * 6.8)
            self.solid(length, 1.2, 0.4, planks)
            self.shapes.box((0, 1.1, 0), (length, 0.15, 0.2), LINE)
            for i in range(int(length / 3)):
                self.shapes.box((-length / 2 + 3 * i, 0.5, 0), (0.15, 1.1, 0.15), LINE)
        self.place(left, PIER)
        self.solid(0.4, 1.2, 14, LINE)
        self.shapes.box((0, 0.6, 0), (0.2, 1.2, 14), LINE)
        self.add_ferris_wheel(left + 13, PIER, 90)

        # Hotels on the city side of the road, palms along the beach side.
        for n, i in enumerate(range(self.beach_road.start + 6, self.beach_road.stop - 6, 2)):
            x, z, heading = self.coast.spot(i, 18.5)
            if -165 < z < 72 and self.fits(x, z, heading - 90, 16, 12, gap=2, road_gap=2.6):
                self.add_hotel(x, z, heading - 90, PASTELS[n // 5 % 5])
        for i in range(self.beach_road.start, self.beach_road.stop, 5):
            x, z, _ = self.coast.spot(i, -11)
            if abs(z - PIER) > 9:
                self.add_palm(x, z)
        for z in (-140, -95, -20, 45, 110):
            self.add_lifeguard_tower(self.shore(z) + 9, z, 270)
        for _ in range(260):
            z = self.rng.uniform(-170, 160)
            x = self.rng.uniform(self.shore(z) + 5, self.road_x(z) - 14)
            if abs(z - PIER) > 11 and self.fits(x, z, 0, 2, 2, gap=5):
                self.rng.choice([self.add_umbrella, self.add_umbrella, self.add_palm])(x, z)
        for z, away, turn, size in ((-130, 40, 20, 1.6), (-95, 70, 160, 2.4), (-10, 45, 200, 1.5),
                                    (30, 90, 30, 3), (90, 50, 120, 1.8)):
            self.add_boat(self.shore(z) - away, z, turn, size)

    def add_docks(self):
        self.add_ship(171, -186, 90)
        for x in (152, 178):
            self.add_dock_crane(x, -161, 180)
        paints = [rgb(196, 78, 50), rgb(48, 104, 148), rgb(64, 132, 88), rgb(214, 160, 48)]
        for x in range(90, 196, 9):
            for z in range(-190, -58, 14):
                turn = 90 * self.rng.randint(0, 1) + self.rng.uniform(-12, 12)
                if self.rng.random() < 0.75 and self.fits(x, z, turn, 2.5, 9, gap=2.8, road_gap=3.5):
                    high, first = self.rng.randint(1, 3), self.rng.randint(0, 3)
                    self.place(x, z, turn)
                    self.solid(2.5, 2.6 * high, 9, paints[first])
                    for level in range(high):
                        self.add_container(2.6 * level, paints[(first + level) % 4])
        for _ in range(80):
            x, z = self.rng.uniform(88, 194), self.rng.uniform(-190, -60)
            if self.fits(x, z, 0, 2.6, 2.6, gap=4.5):
                self.rng.choice([self.add_crate, self.add_barrels])(x, z)

    def add_airport(self):
        for z, paint in ((40, RED), (78, rgb(40, 110, 200)), (116, YELLOW)):
            self.add_plane(131, z, 90, paint)
        self.place(0, 0)
        self.shapes.floor(112, 22, 152, 134, 0.02, rgb(120, 118, 122))
        self.taken.append(self.footprint(132, 78, 0, 40, 112))      # keeps trees off the tarmac
        self.add_hangar(188.5, 60, 270)
        self.add_hangar(188.5, 90, 270)
        self.add_control_tower(190, 25)

    def add_hills(self):
        """Villas beside the winding roads north of the city, and pastel houses south of it."""
        for i in range(self.beach_road.stop - 20, self.coast.pieces - 6, 5):
            for side in (-1, 1):
                x, z, heading = self.coast.spot(i, side * 25)
                turn = heading - side * 90          # the front faces the road
                ahead = math.radians(turn)
                if self.fits(x + 4 * math.sin(ahead), z + 4 * math.cos(ahead), turn, 14, 18, gap=3):
                    self.add_villa(x, z, turn)
        for x in range(-70, 60, 19):
            for z, turn in ((-129, 0), (-153, 180)):
                if self.fits(x, z, turn, 12, 11, gap=4):
                    self.add_house(x, z, turn, self.rng.choice(PASTELS))

    def add_city(self):
        self.add_petrol_station(-22, 52, 0)
        paints = [rgb(196, 170, 142), rgb(150, 156, 184), rgb(180, 98, 80), rgb(214, 206, 200), rgb(92, 104, 132),
                  rgb(120, 116, 128)]
        for size in (19, 15, 11):           # big towers first, smaller ones fill the gaps
            for _ in range(700):
                x, z = self.rng.uniform(-85, 82), self.rng.uniform(-105, 66)
                if self.district(x, z) != "city" or self.road_gap(x, z) < size / 2 + 2:
                    continue
                width, depth = size + self.rng.uniform(-2, 2), size + self.rng.uniform(-2, 2)
                gaps = np.hypot(self.road_points[:, 0] - x, self.road_points[:, 1] - z) - self.road_half
                road = self.roads[self.road_number[gaps.argmin()]]
                turn = road.spot(self.nearest_point(road, x, z))[2]     # line up with the nearest street
                if self.fits(x, z, turn, width, depth, gap=3, road_gap=2.6):
                    central = max(0, 1 - math.hypot(x + 5, z + 25) / 110)       # tallest in the middle
                    height = 11 + 72 * central ** 1.5 * self.rng.uniform(0.7, 1.2)
                    self.add_tower(x, z, turn, width, depth, height, self.rng.choice(paints))

    def add_street_furniture(self):
        # Highway: dividers down the middle, signs above.
        for i in range(8, self.highway.pieces - 8, 6):
            x, z, heading = self.highway.spot(i)
            if self.road_gap(x, z, ignore=self.highway) > 9:
                self.add_median(x, z, heading)
        for i in (32, 97, 170):
            x, z, heading = self.highway.spot(i)
            self.add_road_sign(x, z, heading, self.highway.half)

        # Traffic lights on two corners of every downtown crossing.
        for x in (-50, 8):
            for z in (-110, -50, 10, 70):
                for side, turn in ((1, 270), (-1, 90)):
                    if self.road_gap(x + side * 8.6, z + side * 8.6) > 0.8:
                        self.add_traffic_light(x + side * 8.6, z + side * 8.6, turn)

        # Obstacles on the roads, always on one side only, and parked cars.
        for road in [self.coast, self.highway] + self.streets + self.lanes:
            for i in range(12, road.pieces - 8, 17):
                side = self.rng.choice((-1, 1)) * road.half
                x, z, heading = road.spot(i, 0.5 * side)
                near_start = math.dist((x, z), self.starts[0][:2]) < 40
                if near_start or self.road_gap(x, z, ignore=road) < 9 or not self.is_free(x, z, 5):
                    continue
                kind = self.rng.random()
                if kind < 0.25:
                    self.add_barrier(x, z, heading + 90)
                elif kind < 0.45:
                    self.add_barrels(x, z)
                elif kind < 0.6:
                    for k in range(3):
                        self.add_cone(*road.spot(i + 2 * k, side * (0.25 + 0.25 * k))[:2])
                else:
                    x, z, heading = road.spot(i, 0.8 * side)
                    self.add_street_car(x, z, heading + (0 if side > 0 else 180))

        for road in [self.coast] + self.streets + self.lanes:
            for n, i in enumerate(range(6, road.pieces, 14)):
                side = -1 if n % 2 else 1
                x, z, heading = road.spot(i, side * (road.half + 1.9))
                if self.road_gap(x, z, ignore=road) > 1.5 and self.is_free(x, z, 1):
                    self.add_lamp(x, z, heading - side * 90)
        for x, z, turn in ((52, -28, 20), (78, 110, 170), (50, -130, 10), (112, -40, 60), (112, 130, 90)):
            if self.fits(x, z, turn, 2, 2, gap=2, road_gap=1):
                self.add_billboard(x, z, turn)

    def add_trees(self):
        for _ in range(1100):               # a fixed number of tries, there may not be room for more
            x, z = self.rng.uniform(-100, 196), self.rng.uniform(-196, 196)
            place = self.district(x, z)
            if x < self.road_x(z) or place == "docks":
                continue
            if place == "city":
                if self.fits(x, z, 0, 3, 3, gap=4):
                    self.rng.choice([self.add_planter, self.add_palm])(x, z)
            elif self.fits(x, z, 0, 1, 1, gap=6):
                self.rng.choice([self.add_tree, self.add_tree, self.add_palm])(x, z)


def overlap(first, second):
    """Do two turned rectangles (4 corners each) touch? If a line fits between them, they don't."""
    for shape in (first, second):
        for (ax, az), (bx, bz) in ((shape[0], shape[1]), (shape[1], shape[2])):
            dx, dz = bx - ax, bz - az
            one = [x * dx + z * dz for x, z in first]
            two = [x * dx + z * dz for x, z in second]
            if max(one) <= min(two) or max(two) <= min(one):
                return False
    return True
