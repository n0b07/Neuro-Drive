"""Drive one episode with any policy and log every step to a CSV file."""
import argparse
import csv

import numpy as np

from evaluate import HERE, CarEnv, get_policy

LOG_FILE = HERE / "results" / "episode.csv"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy", help="random, hill_climb, or the path of a saved PyTorch policy")
    parser.add_argument("--seed", type=int, default=1000)
    args = parser.parse_args()

    policy = get_policy(args.policy)
    env = CarEnv()
    observation, info = env.reset(seed=args.seed)
    total_reward, done = 0.0, False
    rows = [[0, *env.position, env.heading, 0, 0, 0, 0]]
    while not done:
        action = np.clip(policy(observation), -1, 1)
        observation, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        done = terminated or truncated
        rows.append([env.steps, *env.position, env.heading, env.speed, *action, total_reward])

    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["step", "x", "y", "heading", "speed", "steering", "throttle", "reward"])
        writer.writerows([row[0], *(round(float(value), 4) for value in row[1:])] for row in rows)
    print(f"{env.steps} steps, reward {total_reward:.1f}, lap done {info['lap_done']}, "
          f"saved {LOG_FILE.name}")


if __name__ == "__main__":
    main()
