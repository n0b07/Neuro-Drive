# Role 2: Game Development & Networking

A 3D driving game made with Ursina, where players see each other's cars live through a TCP server. The map is a 400 x 400 m coastal city at sunset: a beach road with palms and hotels, a downtown grid, a highway, hills with villas, docks and an airport. The game has a chase camera, obstacles with collisions, a health bar, a timer and a minimap.

![Two players on the beach road](screenshot.png)

## Setup

Requires Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run

Use three terminals, all inside `Role2_GameDev_Networking` with the environment activated:

```bash
python server.py     # terminal 1
python game.py       # terminal 2, player 1
python game.py       # terminal 3, player 2
```

To play from another computer on the same network, run `python game.py --host <address of the server computer>`. The game also runs without a server, just with nobody else in it.

| Key | Action |
|---|---|
| Up / Down or W / S | accelerate / brake and reverse |
| Left / Right or A / D | steer |
| R | restart |
| Esc | quit and print the round-trip time report |

## How it works

**Messages (`network.py`).** Every message is one line of JSON. The game sends its state 20 times per second:

```json
{"type": "state", "x": 12.5, "z": -3.1, "heading": 90.0, "speed": 14.2}
```

TCP delivers a stream of bytes, not separate messages, so one read can return half a message or several at once. `read_messages` keeps the bytes in a buffer and cuts it at every newline.

**Threads and queues (`network.py`).** Each game has two background threads, one receiving and one sending. The game loop only puts messages in an outbox queue and takes them out of an inbox queue, and neither action waits.

**Server (`server.py`).** Each client gets its own receiving thread, sending thread and queue, so a slow or broken connection does not affect the others. A state message is passed on to every other player.

**Disconnects.** A client can close its connection, be killed, or go silent. The first two end the read immediately, and silence is caught by a 5 second timeout, since a working client sends a ping every second. In every case the server removes that player, tells the others so the car disappears, and keeps running. If the server stops, the games carry on alone.

**Round-trip time.** Once a second the client sends a ping with its current time. The server returns it, and the difference from the time now is the RTT. The latest value is on screen and a summary is printed on quitting.

**Game (`game.py`).** The car uses the kinematic bicycle model. If a move would touch an obstacle, it is undone, the car bounces back, and it loses 1 health per m/s of speed. Driving into the sea sinks the car. The timer counts how long the car survives and stops when health reaches 0. Position updates arrive 20 times per second but the screen redraws faster, so the other car glides towards its latest position. If a building is between the car and the chase camera, the camera moves closer so it never ends up inside.

**Ramming (`game.py`).** The server only passes messages on, so each game works out its own side of a crash. When the player's car touches another car, the game takes the speed at which the two were closing in, removes that much health and pushes the car away. The other player's game does the same calculation, so both cars take about the same damage.

**Roads (`roads.py`).** Each road is a short list of corner points. City streets stay straight. On the other roads the corners are cut off again and again until the line looks like a curve. Points are then spaced evenly every 2 m. The surface, markings, kerbs, lamps and road obstacles are all placed from those points and the direction of the road at each one. Trees are only planted where they are clear of the roads and far enough apart for a car to fit between them.

**Models (`shapes.py`, `car.py`, `props.py`).** There are no downloaded 3D models. Everything is built in code from boxes, cylinders and lofts (a skin stretched over a row of outlines, used for the car body). `props.py` has one function per object, such as a hotel, a palm or a plane. `ShapeBuilder` joins the shapes into one mesh per 100 m square, because drawing a few large meshes is much faster than drawing thousands of small objects, and squares outside the view can be skipped.

**Lighting (`shapes.py`).** A shader, a small program that the graphics card runs for every pixel, adds sunlight, shadows and distance haze. Every colour also carries a material: plain, car paint, glass, water or glowing. Paint, glass and water mirror the colours of the sky, more strongly at flat angles. Water also has moving waves, and the ground gets fine grain up close.

**Glow (`glow.py`).** The scene is first drawn into a picture instead of the window. The glowing pixels are blurred sideways and then up and down in a copy 4 times smaller, and the result is added back on top, so neon and lit windows spill light around them.

**Effects (`effects.py`).** When the car corners or brakes too hard, it leaves skid marks and smoke, and crashes throw sparks. Smoke and sparks reuse a fixed set of 60 objects, because creating new ones while driving is slow. The effects never change the driving.

**Collisions and the map (`arena.py`).** This file decides where everything goes. Before placing a building or tree it checks that the spot is off the roads, out of the water and clear of other objects. The detailed mesh is only for looks. Each solid object also gets a simple invisible box, and only those boxes are checked for collisions. The same boxes are drawn on the minimap. Random positions use a fixed seed, so every player gets the same map without it being sent over the network.

## Results

Server and two games running on the same laptop:

| Game | Pings | Average RTT | Min | Max |
|---|---|---|---|---|
| Player 1 | 13 | 0.5 ms | 0.3 ms | 0.7 ms |
| Player 2 | 9 | 1.3 ms | 0.2 ms | 8.0 ms |

Both games ran at 56 to 61 frames per second. During the run player 2 left and then the server was stopped, and player 1 kept running without a freeze.

## Limitations

- Each game sees the other car slightly late, so in a fast crash the two players can lose slightly different amounts of health.
- The server trusts the positions it receives, so it would not stop a cheating client.
- A game that loses the server does not reconnect. Restart it to join again.
