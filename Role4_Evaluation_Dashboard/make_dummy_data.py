"""Write made-up results for the dashboard. None of these numbers come from real training."""
from pathlib import Path

import numpy as np
import pandas as pd

RESULTS = Path(__file__).resolve().parent / "results"
EPISODES = 20

# method: (completion rate on clean, training minutes, final reward, learning speed)
METHODS = {
    "PPO-Scratch": (0.80, 42, 480, 3.0),
    "PPO-Pretrained": (0.90, 30, 530, 5.0),
    "Evo": (0.70, 25, 430, 2.2),
    "Evo→PPO": (0.95, 48, 560, 4.0),
}
# condition: how much of the clean completion rate is left
CONDITIONS = {"clean": 1.0, "sensor noise": 0.85, "fog": 0.65}


def make_results(rng):
    rows = []
    for method, (completion, minutes, _, _) in METHODS.items():
        for condition, kept in CONDITIONS.items():
            rate = np.clip(completion * kept + rng.uniform(-0.04, 0.04), 0, 1)
            rate = round(rate * EPISODES) / EPISODES  # a whole number of episodes
            rows.append({
                "method": method,
                "condition": condition,
                "completion_rate": rate,
                "collisions": round((1 - rate) * EPISODES),
                "track_progress": round(rate + (1 - rate) * rng.uniform(0.3, 0.6), 2),
                "training_time": minutes,
            })
    return pd.DataFrame(rows)


def make_curves(rng):
    steps = np.arange(0, 200_001, 5_000)
    rows = []
    for method, (_, _, final, speed) in METHODS.items():
        rewards = final * (1 - np.exp(-speed * steps / steps[-1])) + rng.normal(0, 12, len(steps))
        for step, reward in zip(steps, rewards):
            rows.append({"method": method, "steps": step, "reward": round(reward, 1)})
    return pd.DataFrame(rows)


if __name__ == "__main__":
    rng = np.random.default_rng(0)
    RESULTS.mkdir(exist_ok=True)
    make_results(rng).to_csv(RESULTS / "dummy_results.csv", index=False)
    make_curves(rng).to_csv(RESULTS / "dummy_curves.csv", index=False)
    print("saved dummy_results.csv and dummy_curves.csv")
