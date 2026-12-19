import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from car_env import CarEnv

TRAIN_SEEDS = range(3)          # every candidate is scored on these same starts
TEST_SEEDS = range(100, 110)    # starts the agent never trained on
NOISE = 0.5                     # size of the random change to the weights
RESULTS = Path(__file__).resolve().parent / "results"


def policy(weights, observation):
    """Linear policy: 7 observations + 1 constant in, steering and throttle out."""
    return np.tanh(weights @ np.append(observation, 1.0))


def run_episode(env, weights, seed):
    observation, _ = env.reset(seed=seed)
    total_reward, done = 0.0, False
    while not done:
        observation, reward, terminated, truncated, info = env.step(policy(weights, observation))
        total_reward += reward
        done = terminated or truncated
    return total_reward, info


def score(env, weights):
    return np.mean([run_episode(env, weights, seed)[0] for seed in TRAIN_SEEDS])


def hill_climb(env, iterations, seed):
    rng = np.random.default_rng(seed)
    best_weights = np.zeros((2, 8))
    best_score = score(env, best_weights)
    tried, best_so_far = [best_score], [best_score]
    for i in range(1, iterations + 1):
        candidate = best_weights + NOISE * rng.normal(size=best_weights.shape)
        candidate_score = score(env, candidate)
        if candidate_score > best_score:
            best_weights, best_score = candidate, candidate_score
            print(f"iteration {i}: new best reward {best_score:.1f}")
        tried.append(candidate_score)
        best_so_far.append(best_score)
    return best_weights, tried, best_so_far


def plot(tried, best_so_far, track_length):
    plt.figure(figsize=(8, 5))
    plt.plot(tried, ".", color="silver", label="candidate tried")
    plt.plot(best_so_far, color="tab:blue", label="best so far")
    plt.axhline(track_length, color="tab:green", linestyle="--", label="full lap")
    plt.xlabel("Iteration")
    plt.ylabel(f"Average reward over {len(TRAIN_SEEDS)} episodes")
    plt.title("Hill climbing: reward vs iteration")
    plt.legend()
    plt.tight_layout()
    plt.savefig(RESULTS / "hill_climb.png", dpi=120)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=300)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    env = CarEnv()
    weights, tried, best_so_far = hill_climb(env, args.iterations, args.seed)

    RESULTS.mkdir(exist_ok=True)
    np.save(RESULTS / "best_weights.npy", weights)
    plot(tried, best_so_far, env.track_length)

    results = [run_episode(env, weights, seed) for seed in TEST_SEEDS]
    print(f"first reward {best_so_far[0]:.1f}, best reward {best_so_far[-1]:.1f}")
    print(f"on {len(TEST_SEEDS)} new starts: average reward "
          f"{np.mean([reward for reward, _ in results]):.1f}, "
          f"full laps {sum(info['lap_done'] for _, info in results)}/{len(TEST_SEEDS)}")


if __name__ == "__main__":
    main()
