# Role 4: Evaluation, Visualization & Integration

- A PyTorch driving policy that is saved to disk and loaded back to drive the Common Task car.
- An evaluation script that scores any policy and writes the results to CSV.
- A Streamlit dashboard comparing 4 training methods under 3 conditions, on dummy data.
- A replay viewer for a logged episode.

## Results

20 episodes each, with start points not used in training (`results/evaluation.csv`):

| Policy | Completion rate | Collisions | Average progress | Average reward |
|---|---|---|---|---|
| Random | 0% | 20 | 2.9% | -3.3 |
| Hill climbing (Common Task) | 100% | 0 | 100% | 574.7 |
| PyTorch policy, loaded from disk | 100% | 0 | 100% | 574.7 |

The PyTorch policy learned by copying the hill-climbing driver, so a matching score is expected.

## Setup

Requires Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cd Role4_Evaluation_Dashboard
```

This folder uses the environment and the trained driver from `../CommonTask`, so keep both folders.

## Evaluate a policy

```bash
python evaluate.py random hill_climb results/policy.pt --episodes 20
```

Give one or more policies: `random`, `hill_climb`, or the path of a saved PyTorch policy. The results go to `results/evaluation.csv`. To score something else from code, pass `evaluate()` any function that takes an observation and returns `[steering, throttle]`.

To train the PyTorch policy again (about 20 seconds):

```bash
python train_policy.py
```

## Dashboard

```bash
streamlit run dashboard.py
```

![Dashboard](results/dashboard.png)

Pick clean, sensor noise or fog to compare completion rate, track progress, collisions and training time. The training curves are below.

**All dashboard numbers are dummy data**, as the task asks. They are made by `make_dummy_data.py` and do not come from real training.

## Replay an episode

```bash
python record_episode.py results/policy.pt     # drives once, writes results/episode.csv
python replay.py                               # plays it back
```

![Replay viewer](results/replay.png)

Space pauses, Left and Right skip 2 seconds, R restarts, Esc quits.

## How it works

| File | What it does |
|---|---|
| `policy.py` | The network (7 inputs, two hidden layers of 32, 2 outputs), plus saving and loading its weights |
| `train_policy.py` | Records 20 episodes of the hill-climbing driver and trains the network to give the same actions. The car is pushed around a little while recording, so the network also sees how to recover |
| `evaluate.py` | Runs each policy on the same seeded episodes and writes the averages |
| `make_dummy_data.py` | Writes the made-up dashboard data |
| `dashboard.py` | The Streamlit page |
| `record_episode.py` | Logs position, heading, speed, actions and reward at every step |
| `replay.py` | Draws the track and moves the car along the logged positions |
