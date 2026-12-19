import csv
from pathlib import Path

import numpy as np

from car_env import CarEnv

EPISODES = 10
LOG_FILE = Path(__file__).resolve().parent / "results" / "random_agent.csv"


def main():
    env = CarEnv()
    env.action_space.seed(0)  # makes the random actions repeatable
    rows = []
    for episode in range(EPISODES):
        env.reset(seed=episode)
        total_reward, done = 0.0, False
        while not done:
            _, reward, terminated, truncated, info = env.step(env.action_space.sample())
            total_reward += reward
            done = terminated or truncated
        rows.append([episode, round(total_reward, 2), env.steps, info["crashed"]])
        print(f"episode {episode}: reward {total_reward:7.2f}, length {env.steps:4d}, "
              f"crashed {info['crashed']}")

    average_reward = np.mean([row[1] for row in rows])
    average_length = np.mean([row[2] for row in rows])
    print(f"average reward {average_reward:.2f}, average length {average_length:.1f} steps")

    LOG_FILE.parent.mkdir(exist_ok=True)
    with open(LOG_FILE, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["episode", "reward", "length", "crashed"])
        writer.writerows(rows)
        writer.writerow(["average", round(average_reward, 2), round(average_length, 1), ""])


if __name__ == "__main__":
    main()
