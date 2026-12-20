# Role 3: Autonomous Driving & Simulation

A 2D driving simulation with a kinematic bicycle model, a track generator that makes a different closed road for every seed, and 9 ray-cast distance sensors. You drive it with the keyboard in a Pygame window.

![Driving window](screenshot.png)

## Setup

Requires Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
cd Role3_Driving_Simulation
python main.py              # track 0
python main.py --seed 7     # any other track
```

| Key | Action |
|---|---|
| Up / Down or W / S | accelerate / brake and reverse |
| Left / Right or A / D | steer |
| F | fog on/off |
| N | sensor noise on/off |
| R | restart on the same track |
| T | next track |
| Esc | quit |

## How it works

**Bicycle model (`bicycle.py`).** The car is treated as one steered front wheel and one rear wheel. Each step:

```
speed   += (throttle * 8 - 0.4 * speed) * dt
heading += speed / wheelbase * tan(steering angle) * dt
x, y    += speed * (cos(heading), sin(heading)) * dt
```

The wheelbase is 2.5 m and the steering limit is 30 degrees, so the tightest turn has a radius of 2.5 / tan(30) = 4.33 m. Drag cancels full throttle at 8 / 0.4 = 20 m/s, which is the top speed.

**Track generator (`track.py`).** The seed places 14 corners around a circle, each at a random distance from the middle. The corners are rounded by repeatedly cutting them off, the points are spaced evenly, and the line is moved 5 m to each side to make the edges. A road whose edge folds over itself in a tight corner is rejected and drawn again. The same seed always gives the same road.

**Ray sensors (`sensors.py`).** 9 rays from -90 to 90 degrees. Each ray is intersected with every wall segment, and the nearest hit in front of the car is returned, up to 40 m.

**Fog and noise.** Fog shortens the sensor range from 40 m to 12 m. Noise adds a random error with a standard deviation of 1 m to every ray.

**Driving window (`main.py`).** Reads the keys, updates the car and sensors, and draws everything 60 times per second. A held key turns the wheel gradually, and the wheel turns less at high speed so the car stays controllable. Leaving the road stops the car until you restart.
