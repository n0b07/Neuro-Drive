# Common Task: 2D car environment

A custom Gymnasium environment where a car has to drive one lap of a closed 574 m track, plus a random agent and a hill-climbing agent that learns to finish the lap.

## Results

| Agent | Average reward | Full laps |
|---|---|---|
| Random, 10 episodes | -4.2 (average length 161.5 steps) | 0/10 |
| Hill climbing after 300 iterations, 10 starts not used in training | 574.7 | 10/10 |

![Reward vs iteration](results/hill_climb.png)

## Setup

Requires Python 3.12. From the repository root:

```bash
python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). On macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```bash
cd CommonTask
python random_agent.py     # 10 random episodes, writes results/random_agent.csv
python hill_climb.py       # trains for 300 iterations (about 1.5 minutes), writes the plot and weights
```

`hill_climb.py` also takes `--iterations` and `--seed`.

## The environment (`car_env.py`)

| | |
|---|---|
| Observation (7) | 5 ray distances at -90, -45, 0, 45 and 90 degrees (divided by the 30 m range), speed (divided by 15 m/s), previous steering |
| Action (2) | steering and throttle, each from -1 to 1. Steering +1 is full left, throttle -1 is full brake |
| Reward | metres gained along the centre line in that step, minus 20 for leaving the road |
| Episode ends | on a crash, on a full lap, or after 1000 steps (100 seconds) |
| Reset | the seed picks the start point and a small change in heading, so the same seed always gives the same start |

Driving backwards gives negative reward, and standing still gives 0.

## The hill-climbing agent (`hill_climb.py`)

The policy is linear: the 7 observations and a constant are multiplied by 16 weights, and `tanh` keeps steering and throttle between -1 and 1.

1. Start with all weights at 0 (the car stands still).
2. Add random noise to the best weights so far.
3. Drive 3 episodes with fixed starts and average the reward.
4. Keep the new weights only if that average is higher. Repeat.

## Limitation

Hill climbing can get stuck, because it only accepts a change that helps immediately. With 10 different training seeds, 8 learned to finish the lap within 300 iterations and 2 (seeds 0 and 8) stayed below a reward of 100. Other noise sizes (0.25, 1.0 and 2.0) did not remove the problem. The results above use the default, seed 1.
