import argparse
import atexit
import math

from ursina import (
    BoxCollider, Circle, DirectionalLight, Entity, Mesh, Sky, Text, Ursina, Vec3,
    application, camera, clamp, color, held_keys, lerp, lerp_angle, raycast, time,
)

from arena import ARENA, Arena
from car import Car, paint_for
from effects import Effects
from glow import add_glow
from network import PORT, NetworkClient
from shapes import plain

ACCELERATION = 14.0             # m/s^2 at full throttle
DRAG = 0.42                     # speed lost per second, as a fraction of the speed
MAX_REVERSE = 8.0               # m/s
WHEELBASE = 2.5                 # metres between the front and rear axle
MAX_STEER = 30                  # degrees
MAX_HEALTH = 100
DAMAGE = 1.0                    # health lost per m/s of speed in a crash
RAM_PAUSE = 0.5                 # seconds before the same two cars can hit each other again
SEND_INTERVAL = 0.05            # seconds between position updates (20 per second)


class Minimap(Entity):
    """The arena seen from above. Its children use -0.5 to 0.5 across the square."""

    def __init__(self, arena):
        super().__init__(parent=camera.ui, model="quad", color=color.rgb32(98, 124, 72),
                         scale=0.4, position=(0.5 * camera.aspect_ratio - 0.22, -0.28))
        vertices, triangles, colors = [], [], []
        for corners, paint in arena.map_shapes:
            first = len(vertices)
            vertices += [(x / (2 * ARENA), z / (2 * ARENA), 0) for x, z in corners]
            colors += [plain(paint)] * 4
            triangles += [first, first + 1, first + 2, first, first + 2, first + 3]
        Entity(parent=self, z=-0.05, model=Mesh(vertices=vertices, triangles=triangles, colors=colors))

    def add_marker(self, marker_color):
        return Entity(parent=self, model=Circle(3), color=plain(marker_color), scale=(0.045, 0.065))

    def place(self, marker, entity):
        marker.position = (entity.x / (2 * ARENA), entity.z / (2 * ARENA), -0.1)
        marker.rotation_z = entity.rotation_y


class OtherPlayer:
    """Another player's car. Moves smoothly towards the last position received."""

    def __init__(self, player_id, state, minimap):
        self.car = Car(player_id)
        self.marker = minimap.add_marker(paint_for(player_id))
        self.minimap = minimap
        self.state = state
        self.car.position = (state["x"], 0, state["z"])
        self.car.rotation_y = state["heading"]
        self.car.collider = BoxCollider(self.car, center=(0, 0.8, 0), size=(1.9, 1.2, 4.2))

    def update(self):
        # Updates arrive 20 times a second but the screen redraws 60 times,
        # so close part of the gap every frame instead of jumping.
        part = min(1, 12 * time.dt)
        self.car.x = lerp(self.car.x, self.state["x"], part)
        self.car.z = lerp(self.car.z, self.state["z"], part)
        self.car.rotation_y = lerp_angle(self.car.rotation_y, self.state["heading"], part)
        self.car.turn_wheels(self.state["speed"] * time.dt)
        self.minimap.place(self.marker, self.car)

    def remove(self):
        self.car.collider = None
        for entity in (self.car, self.marker):
            entity.disable()


class Game(Entity):
    """Ursina calls update() every frame and input() on every key press."""

    def __init__(self, network, arena):
        super().__init__()
        self.network = network
        self.arena = arena
        self.effects = Effects()
        self.others = {}            # player id -> OtherPlayer
        self.player_id = 1
        self.next_send = 0.0

        self.car = Car(self.player_id)
        self.car.collider = BoxCollider(self.car, center=(0, 0.8, 0), size=(1.9, 1.2, 4.2))

        self.minimap = Minimap(self.arena)
        self.marker = self.minimap.add_marker(paint_for(self.player_id))
        left = -0.5 * camera.aspect_ratio + 0.03
        panel = color.rgba32(20, 20, 20, 200)
        Entity(parent=camera.ui, model="quad", color=panel, origin=(-0.5, 0.5),
               position=(left - 0.015, 0.485, 0.1), scale=(0.44, 0.2))
        Entity(parent=camera.ui, model="quad", color=panel, position=(0, 0.445, 0.1), scale=(0.24, 0.08))
        Entity(parent=camera.ui, model="quad", color=color.black, origin=(-0.5, 0),
               position=(left, 0.45), scale=(0.41, 0.04))
        self.health_bar = Entity(parent=camera.ui, model="quad", color=color.lime, origin=(-0.5, 0),
                                 position=(left + 0.005, 0.45, -0.1), scale=(0.4, 0.03))
        self.info = Text(position=(left, 0.415))
        self.timer = Text(position=(0, 0.47), origin=(0, 0.5), scale=2)
        self.message = Text(position=(0, 0.1), origin=(0, 0), scale=2.5, color=color.red)
        self.restart()

    def restart(self):
        x, z, heading = self.arena.starts[(self.player_id - 1) % len(self.arena.starts)]
        self.car.position = (x, 0, z)
        self.car.rotation_y = heading
        self.speed = 0.0
        self.push = Vec3(0, 0, 0)   # sideways shove from being rammed, fades out quickly
        self.next_ram = 0.0
        self.steer = 0.0            # -1 is full left, 1 is full right
        self.health = MAX_HEALTH
        self.seconds = 0.0
        self.message.text = ""
        self.move_camera(1)

    def input(self, key):
        if key == "r":
            self.restart()
        elif key == "escape":
            application.quit()

    def update(self):
        dt = min(time.dt, 0.05)     # a slow frame must not make the car jump through a wall
        if self.health > 0:
            self.seconds += time.dt
            self.drive(dt)
            braking = self.speed > 6 and max(held_keys["s"], held_keys["down arrow"]) > 0
            self.effects.tyres(self.car, self.speed, braking)
        self.exchange_messages()
        for other in self.others.values():
            other.update()
            self.effects.tyres(other.car, other.state["speed"])
        self.move_camera(min(1, 6 * time.dt))
        self.draw_hud()

    def drive(self, dt):
        throttle = max(held_keys["w"], held_keys["up arrow"]) - max(held_keys["s"], held_keys["down arrow"])
        turn = max(held_keys["d"], held_keys["right arrow"]) - max(held_keys["a"], held_keys["left arrow"])

        # Keys are only on or off, so the wheel turns gradually, and less at high speed.
        target = turn / (1 + abs(self.speed) / 10)
        self.steer += clamp(target - self.steer, -4 * dt, 4 * dt)

        self.speed += (throttle * ACCELERATION - DRAG * self.speed) * dt
        self.speed = max(self.speed, -MAX_REVERSE)

        old_position = self.car.position
        old_heading = self.car.rotation_y
        steer_angle = math.radians(self.steer * MAX_STEER)
        self.car.rotation_y += math.degrees(self.speed / WHEELBASE * math.tan(steer_angle) * dt)
        self.car.position += (self.car.forward * self.speed + self.push) * dt
        self.push *= max(0, 1 - 3 * dt)
        self.car.turn_wheels(self.speed * dt, self.steer * MAX_STEER)

        if self.car.intersects(self.arena.obstacles).hit:
            # Undo the move so the car never ends up inside something, then bounce.
            self.car.position = old_position
            self.car.rotation_y = old_heading
            self.push = Vec3(0, 0, 0)
            impact = abs(self.speed)
            if impact > 2:
                nose = self.car.forward * (2.1 if self.speed > 0 else -2.1)
                self.effects.sparks(self.car.position + nose + Vec3(0, 0.6, 0), impact)
            self.speed *= -0.4
            self.take_damage(impact)
        elif self.arena.in_water(self.car.x, self.car.z):
            self.car.y = -0.7
            self.take_damage(1000, "SUNK")

        self.next_ram -= dt
        for other in self.others.values():
            if self.next_ram <= 0 and self.health > 0 and self.car.intersects(other.car).hit:
                self.ram(other)

    def ram(self, other):
        """Another car touched us. The other player's game works out their side of it."""
        their_speed = other.car.forward * other.state["speed"]
        away = self.car.position - other.car.position
        away.y = 0
        away = away.normalized() if away.length() > 0.01 else self.car.right
        # How fast the two cars were closing in on each other.
        impact = max(0, (their_speed - self.car.forward * self.speed).dot(away))
        self.push = away * (3 + 0.6 * impact)
        self.effects.sparks((self.car.position + other.car.position) / 2 + Vec3(0, 0.6, 0), impact)
        self.speed *= 0.5
        self.next_ram = RAM_PAUSE
        self.take_damage(impact)

    def take_damage(self, impact, reason="WRECKED"):
        if impact > 2:              # a gentle touch does no damage
            self.health = max(0, self.health - DAMAGE * impact)
        if self.health == 0:
            self.speed = 0
            self.message.text = f"{reason}\npress R to restart"

    def exchange_messages(self):
        """Handle everything in the inbox and send our own state. Never waits."""
        for message in self.network.get_messages():
            player_id = message["id"]
            if message["type"] == "welcome":
                self.player_id = player_id
                self.car.set_paint(player_id)
                self.marker.color = plain(paint_for(player_id))
                self.restart()
            elif message["type"] == "state":
                if player_id not in self.others:
                    self.others[player_id] = OtherPlayer(player_id, message, self.minimap)
                self.others[player_id].state = message
            elif message["type"] == "left" and player_id in self.others:
                self.remove_player(player_id)

        if self.network.status == "offline":
            for player_id in list(self.others):
                self.remove_player(player_id)

        self.next_send -= time.dt
        if self.next_send <= 0:
            self.next_send = SEND_INTERVAL
            self.network.send({
                "type": "state", "x": round(self.car.x, 3), "z": round(self.car.z, 3),
                "heading": round(self.car.rotation_y, 2), "speed": round(self.speed, 2),
            })

    def remove_player(self, player_id):
        other = self.others.pop(player_id)
        self.effects.forget(other.car)
        other.remove()

    def move_camera(self, part):
        """Chase camera: glide to a point behind and above the car, looking just ahead of it."""
        start = self.car.position + Vec3(0, 1, 0)
        offset = self.car.forward * -10.5 + Vec3(0, 4, 0)
        # If a building is in the way, stop just before it so the camera never goes inside.
        wall = raycast(start, offset.normalized(), offset.length(), self.arena.buildings)
        if wall.hit:
            offset = offset.normalized() * max(2, wall.distance - 1)
        behind = start + offset
        camera.position = lerp(camera.position, behind, part)
        camera.look_at(self.car.position + self.car.forward * 6 + Vec3(0, 0.8, 0))
        camera.rotation_z = 0

    def draw_hud(self):
        self.health_bar.scale_x = 0.4 * self.health / MAX_HEALTH
        self.health_bar.color = color.lime if self.health > 40 else color.red
        self.timer.text = f"{int(self.seconds // 60):02d}:{self.seconds % 60:04.1f}"
        self.minimap.place(self.marker, self.car)

        lines = [f"Health {self.health:.0f}   Speed {abs(self.speed):.0f} m/s", f"Server: {self.network.status}"]
        if self.network.status == "connected" and self.network.rtts:
            lines[1] += f"   RTT {self.network.rtts[-1]:.1f} ms"
        for player_id, other in self.others.items():
            lines.append(f"Player {player_id}: {abs(other.state['speed']):.0f} m/s")
        self.info.text = "\n".join(lines)


def print_rtt_report(network):
    rtts = network.rtts
    if rtts:
        print(f"Round-trip time over {len(rtts)} pings: average {sum(rtts) / len(rtts):.1f} ms, "
              f"min {min(rtts):.1f} ms, max {max(rtts):.1f} ms", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1", help="address of the computer running server.py")
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()

    app = Ursina(title="NeuroDrive", size=(1280, 720), development_mode=False, fullscreen=False)
    camera.fov = 65             # a wide view, so more of the road is visible
    camera.clip_plane_near = 0.5
    camera.clip_plane_far = 1200
    Sky(texture="sky_sunset")

    arena = Arena()

    # One low sun with shadows that cover the whole arena.
    sun = DirectionalLight(shadow_map_resolution=(4096, 4096))
    sun.look_at(Vec3(1, -0.75, 0.35))
    lens = sun._light.get_lens()
    lens.set_film_offset((0, 0))
    lens.set_film_size(580, 580)
    lens.set_near_far(-450, 450)
    add_glow(app.win, app.cam)
    app.step()          # draw once before connecting: the slow first frame would hold up the first pings

    network = NetworkClient(args.host, args.port)
    atexit.register(print_rtt_report, network)
    Game(network, arena)
    app.run()


if __name__ == "__main__":
    main()
