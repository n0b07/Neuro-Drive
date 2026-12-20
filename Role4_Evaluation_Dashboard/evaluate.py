"""Run any policy for N seeded episodes and write the results to a CSV file."""
import argparse
import csv
import sys
from pathlib import Path

import numpy as np

from policy import load_policy

HERE = Path(__file__).resolve().parent
COMMON_TASK = HERE.parent / "CommonTask"
sys.path.insert(0, str(COMMON_TASK))
import hill_climb
from car_env import CarEnv

CSV_FILE = HERE / "results" / "evaluation.csv"
FIRST_SEED = 1000       # far from the seeds used in training


def get_policy(name):
    """Return a function that turns an observation into an action."""
    if name == "random":
        rng = np.random.default_rng(0)
        return lambda observation: rng.uniform(-1, 1, 2)
    if name == "hill_climb":
        weights = np.load(COMMON_TASK / "results" / "best_weights.npy")
        return lambda observation: hill_climb.policy(weights, observation)
    return load_policy(name).act  # anything else is the path of a saved PyTorch policy


def evaluate(policy, episodes):
    """policy can be any function: observation in, [steering, throttle] out."""
    env = CarEnv()
    laps, crashes, progress, rewards = [], [], [], []
    for seed in range(FIRST_SEED, FIRST_SEED + episodes):
        observation, info = env.reset(seed=seed)
        total_reward, done = 0.0, False
        while not done:
            observation, reward, terminated, truncated, info = env.step(policy(observation))
            total_reward += reward
            done = terminated or truncated
        laps.append(info["lap_done"])
        crashes.append(info["crashed"])
        progress.append(info["progress"])
        rewards.append(total_reward)
    return {
        "episodes": episodes,
        "completion_rate": round(float(np.mean(laps)), 3),
        "collisions": sum(crashes),
        "average_progress": round(float(np.mean(progress)), 3),
        "average_reward": round(float(np.mean(rewards)), 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policies", nargs="+",
                        help="random, hill_climb, or the path of a saved PyTorch policy")
    parser.add_argument("--episodes", type=int, default=20)
    args = parser.parse_args()

    rows = []
    for name in args.policies:
        rows.append({"policy": Path(name).name, **evaluate(get_policy(name), args.episodes)})
        print(rows[-1])

    CSV_FILE.parent.mkdir(exist_ok=True)
    with open(CSV_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"saved {CSV_FILE.name}")


if __name__ == "__main__":
    main()
