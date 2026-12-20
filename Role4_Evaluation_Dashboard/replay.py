"""Play back an episode logged by record_episode.py."""
import argparse
import math

import numpy as np
import pandas as pd
import pygame

from evaluate import HERE, CarEnv

WIDTH, HEIGHT = 1000, 740
MARGIN = 60
STEPS_PER_SECOND = 10       # the environment moves 0.1 s per step, so this is real time
SKIP = 20                   # steps jumped by the left and right keys

GRASS = (86, 160, 100)
ROAD = (70, 70, 75)
TRAIL = (255, 210, 60)
CAR = (225, 60, 50)
STRIPE = (245, 245, 245)
GLASS = (35, 45, 60)
TYRE = (20, 20, 20)
LAMP = (255, 240, 170)
CAR_LENGTH = 6.5            # metres, drawn bigger than the real 4 m so it is easy to see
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


class Replay:
    def __init__(self, log):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("NeuroDrive: episode replay")
        self.font = pygame.font.SysFont("consolas", 18)

        self.log = log
        self.last = len(log) - 1
        self.position = 0.0     # which step is showing, can be between two steps
        self.playing = True

        self.car_image = make_car_image()
        env = CarEnv()
        low, high = env.wall_starts.min(axis=0), env.wall_starts.max(axis=0)
        self.middle = (low + high) / 2
        self.scale = min((WIDTH - 2 * MARGIN) / (high - low)[0],
                         (HEIGHT - 2 * MARGIN) / (high - low)[1])
        self.left = [self.to_screen(*point) for point in env.left]
        self.right = [self.to_screen(*point) for point in env.right]
        self.trail = [self.to_screen(x, y) for x, y in zip(log["x"], log["y"])]

    def to_screen(self, x, y):
        return (WIDTH / 2 + (x - self.middle[0]) * self.scale,
                HEIGHT / 2 - (y - self.middle[1]) * self.scale)

    def value(self, column):
        """Value at the current position, blended between the two nearest steps."""
        return float(np.interp(self.position, self.log["step"], self.log[column]))

    def handle_key(self, key):
        if key == pygame.K_SPACE:
            self.playing = not self.playing
        elif key == pygame.K_r:
            self.position, self.playing = 0.0, True
        elif key == pygame.K_LEFT:
            self.position = max(0, self.position - SKIP)
        elif key == pygame.K_RIGHT:
            self.position = min(self.last, self.position + SKIP)

    def update(self, dt):
        if self.playing:
            self.position = min(self.last, self.position + dt * STEPS_PER_SECOND)

    def draw(self):
        self.screen.fill(GRASS)
        pygame.draw.polygon(self.screen, ROAD, self.right)
        pygame.draw.polygon(self.screen, GRASS, self.left)

        car = self.to_screen(self.value("x"), self.value("y"))
        driven = self.trail[:int(self.position) + 1] + [car]
        pygame.draw.aalines(self.screen, TRAIL, False, driven)

        size = CAR_LENGTH * self.scale / self.car_image.get_width()
        image = pygame.transform.rotozoom(
            self.car_image, math.degrees(self.value("heading")), size)
        self.screen.blit(image, image.get_rect(center=car))

        status = "finished" if self.position == self.last else "playing" if self.playing else "paused"
        self.write(f"Step {int(self.position)}/{self.last} ({status})   "
                   f"Speed {self.value('speed'):4.1f} m/s   "
                   f"Steering {self.value('steering'):+.2f}   "
                   f"Throttle {self.value('throttle'):+.2f}   "
                   f"Reward {self.value('reward'):.0f}", 10)
        self.write("Space: pause   Left/Right: skip 2 s   R: restart   Esc: quit", HEIGHT - 28)
        pygame.display.flip()

    def write(self, text, y):
        self.screen.blit(self.font.render(text, True, TEXT), (10, y))

    def run(self):
        clock = pygame.time.Clock()
        while True:
            dt = clock.tick(60) / 1000
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
                    self.handle_key(event.key)
            self.update(dt)
            self.draw()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", nargs="?", default=HERE / "results" / "episode.csv")
    Replay(pd.read_csv(parser.parse_args().log)).run()
    pygame.quit()
