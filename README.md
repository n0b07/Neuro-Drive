# Neuro-Drive

Simulated cars, from learning to drive to racing a friend over a network. The repository contains the Common Task and Roles 2, 3 and 4, each in its own folder with its own README.

| Folder | What it is | Bonus included |
|---|---|---|
| [CommonTask](CommonTask) | A Gymnasium car environment, a random agent and a hill-climbing agent that learns to finish the lap | |
| [Role2_GameDev_Networking](Role2_GameDev_Networking) | A 3D multiplayer driving game made with Ursina, with a TCP server | Minimap |
| [Role3_Driving_Simulation](Role3_Driving_Simulation) | A bicycle model, a random track generator and ray sensors, driven with the keyboard | Sensor noise and fog |
| [Role4_Evaluation_Dashboard](Role4_Evaluation_Dashboard) | A PyTorch driving policy, an evaluation script and a Streamlit dashboard | Episode replay viewer |

Role 1 (AI & ML) was not attempted.

![Two players in the Role 2 game](Role2_GameDev_Networking/screenshot.png)

## Setup

Requires Python 3.12. One environment covers every folder:

```bash
git clone https://github.com/n0b07/Neuro-Drive.git
cd Neuro-Drive
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Quick start

Run each block from the repository root with the environment activated.

**Common Task:** train the hill-climbing agent (about 1.5 minutes).

```bash
cd CommonTask
python hill_climb.py
```

**Role 2:** use three terminals, all inside `Role2_GameDev_Networking`.

```bash
python server.py     # terminal 1
python game.py       # terminal 2, player 1
python game.py       # terminal 3, player 2
```

**Role 3:** drive with WASD or the arrow keys.

```bash
cd Role3_Driving_Simulation
python main.py
```

**Role 4:** open the dashboard, or play back a recorded episode.

```bash
cd Role4_Evaluation_Dashboard
streamlit run dashboard.py     # opens in the browser, Ctrl+C to stop
python replay.py
```

## Results

| Part | Result |
|---|---|
| Common Task | Hill climbing finishes the lap from 10 out of 10 starts not used in training. The random agent finishes 0 out of 10 |
| Role 2 | Average round-trip time of 0.5 ms and 1.3 ms for two players on one laptop, at 56 to 61 frames per second |
| Role 3 | All 200 seeds tested gave a usable road. In a separate test, a simple driver using only the 9 rays finished 60 out of 60 tracks, also with noise or fog |
| Role 4 | The PyTorch policy, loaded from disk, finishes 20 out of 20 laps. The dashboard itself uses dummy data, as the task asks |

Role 4 uses the environment and the trained driver from `CommonTask`, so keep both folders. The other folders work on their own.
