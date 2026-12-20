import argparse
import math

import numpy as np
import pygame

from bicycle import Bicycle
from sensors import RAY_ANGLES, read_sensors
from track import HALF_WIDTH, Track

WIDTH, HEIGHT = 1000, 800
MARGIN = 80             # pixels of grass around the track, leaves room for the text
FPS = 60
CAR_WIDTH = 2.0         # metres, used to decide when the car is off the road
DRAWN_LENGTH = 6.5      # metres, drawn bigger than the real 4 m so it is easy to see
STEERING_RATE = 3.0     # how fast a held key turns the wheel, per second

GRASS = (86, 160, 100)
ROAD = (70, 70, 75)
LINE = (190, 190, 190)
CAR = (225, 60, 50)
STRIPE = (245, 245, 245)
GLASS = (35, 45, 60)
TYRE = (20, 20, 20)
LAMP = (255, 240, 170)
RAY = (255, 210, 60)
TEXT = (255, 255, 255)


def make_car_image():
    """Draw the car from above, pointing right. It is drawn large and shrunk later."""
    image = pygame.Surface((260, 130), pygame.SRCALPHA)  # transparent background
    for x in (40, 180):
        for y in (4, 106):
            pygame.draw.rect(image, TYRE, (x, y, 46, 20), border_radius=6)
    pygame.draw.rect(image, CAR, (8, 14, 244, 102), border_radius=34)
    pygame.draw.rect(image, STRIPE, (10, 55, 240, 20))
    pygame.draw.rect(image, GLASS, (62, 26, 110, 78), border_radius=20)  # windows
    pygame.draw.rect(image, CAR, (84, 34, 56, 62), border_radius=10)     # roof
    pygame.draw.rect(image, STRIPE, (84, 55, 56, 20))
    for y in (26, 88):
        pygame.draw.rect(image, LAMP, (234, y, 14, 16), border_radius=5)
    return image


class Game:
    def __init__(self, seed):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("NeuroDrive: driving simulation")
        self.font = pygame.font.SysFont("consolas", 18)
        self.car_image = make_car_image()
        self.rng = np.random.default_rng()  # for sensor noise
        self.fog = False
        self.noise = False
        self.load_track(seed)

    def load_track(self, seed):
        self.seed = seed
        self.track = Track(seed)
        # Scale the whole track to fit the window.
        edges = np.concatenate([self.track.left, self.track.right])
        low, high = edges.min(axis=0), edges.max(axis=0)
        self.middle = (low + high) / 2
        self.scale = min((WIDTH - 2 * MARGIN) / (high - low)[0],
                         (HEIGHT - 2 * MARGIN) / (high - low)[1])
        self.restart()

    def restart(self):
        self.car = Bicycle(*self.track.start_pose())
        self.steering = 0.0
        self.crashed = False
        self.distances = self.sense()

    def sense(self):
        return read_sensors(self.car, self.track, self.fog, self.noise, self.rng)

    def to_screen(self, x, y):
        """Metres to pixels. The y axis is flipped because pixels count downwards."""
        return (WIDTH / 2 + (x - self.middle[0]) * self.scale,
                HEIGHT / 2 - (y - self.middle[1]) * self.scale)

    def handle_key(self, key):
        if key == pygame.K_f:
            self.fog = not self.fog
        elif key == pygame.K_n:
            self.noise = not self.noise
        elif key == pygame.K_r:
            self.restart()
        elif key == pygame.K_t:
            self.load_track(self.seed + 1)

    def update(self, keys, dt):
        up = keys[pygame.K_UP] or keys[pygame.K_w]
        down = keys[pygame.K_DOWN] or keys[pygame.K_s]
        left = keys[pygame.K_LEFT] or keys[pygame.K_a]
        right = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        throttle = up - down
        target = left - right
        # Turn less at high speed, otherwise a key press spins the car.
        target /= 1 + abs(self.car.speed) / 5
        # Move the wheel towards the target gradually.
        change = STEERING_RATE * dt
        self.steering += max(-change, min(change, target - self.steering))

        if not self.crashed:
            self.car.update(throttle, self.steering, dt)
            off_centre = self.track.distance_from_centre(self.car.x, self.car.y)
            if off_centre > HALF_WIDTH - CAR_WIDTH / 2:
                self.crashed = True
                self.car.speed = 0.0
        self.distances = self.sense()

    def draw(self):
        self.screen.fill(GRASS)
        # The track runs anticlockwise, so the right edge is the outer one.
        pygame.draw.polygon(self.screen, ROAD, [self.to_screen(*p) for p in self.track.right])
        pygame.draw.polygon(self.screen, GRASS, [self.to_screen(*p) for p in self.track.left])
        for edge in (self.track.left, self.track.right):
            pygame.draw.aalines(self.screen, LINE, True, [self.to_screen(*p) for p in edge])
        self.draw_rays()
        self.draw_car()
        self.draw_text()
        pygame.display.flip()

    def draw_rays(self):
        start = self.to_screen(self.car.x, self.car.y)
        for angle, distance in zip(self.car.heading + RAY_ANGLES, self.distances):
            end = self.to_screen(self.car.x + distance * math.cos(angle),
                                 self.car.y + distance * math.sin(angle))
            pygame.draw.aaline(self.screen, RAY, start, end)
            pygame.draw.circle(self.screen, RAY, end, 3)

    def draw_car(self):
        size = DRAWN_LENGTH * self.scale / self.car_image.get_width()
        image = pygame.transform.rotozoom(self.car_image, math.degrees(self.car.heading), size)
        centre = self.to_screen(self.car.x, self.car.y)
        self.screen.blit(image, image.get_rect(center=centre))

    def draw_text(self):
        lines = [
            f"Track seed {self.seed}   Speed {self.car.speed:5.1f} m/s   "
            f"Fog {'ON' if self.fog else 'off'}   Noise {'ON' if self.noise else 'off'}",
            "Rays (right to left, m): " + " ".join(f"{d:4.1f}" for d in self.distances),
        ]
        if self.crashed:
            lines.append("Off the road! Press R to restart.")
        for i, line in enumerate(lines):
            self.screen.blit(self.font.render(line, True, TEXT), (10, 8 + 22 * i))
        controls = "Arrows/WASD: drive   F: fog   N: noise   R: restart   T: next track   Esc: quit"
        self.screen.blit(self.font.render(controls, True, TEXT), (10, HEIGHT - 28))

    def run(self):
        clock = pygame.time.Clock()
        while True:
            dt = min(clock.tick(FPS) / 1000, 0.05)  # a slow frame must not become a big jump
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    self.handle_key(event.key)
            self.update(pygame.key.get_pressed(), dt)
            self.draw()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0, help="which track to drive")
    Game(parser.parse_args().seed).run()
    pygame.quit()
