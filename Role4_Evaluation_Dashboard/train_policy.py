"""Train the PyTorch policy to copy the hill-climbing driver from the Common Task."""
import sys
from pathlib import Path

import numpy as np
import torch
from torch import nn

from policy import DrivingPolicy, save_policy

HERE = Path(__file__).resolve().parent
COMMON_TASK = HERE.parent / "CommonTask"
sys.path.insert(0, str(COMMON_TASK))
import hill_climb
from car_env import CarEnv

EPISODES = 20
WOBBLE = 0.3        # random change to the actions while collecting examples
EPOCHS = 300
MODEL_FILE = HERE / "results" / "policy.pt"


def collect_examples():
    """Let the hill-climbing driver drive, and record what it sees and does."""
    weights = np.load(COMMON_TASK / "results" / "best_weights.npy")
    rng = np.random.default_rng(0)
    env = CarEnv()
    observations, actions = [], []
    for seed in range(EPISODES):
        observation, _ = env.reset(seed=seed)
        done = False
        while not done:
            action = hill_climb.policy(weights, observation)
            observations.append(observation)
            actions.append(action)
            # Drive slightly wrong, so the examples also show how to recover.
            wobbly = action + rng.normal(0, WOBBLE, 2)
            observation, _, terminated, truncated, _ = env.step(wobbly)
            done = terminated or truncated
    return (torch.tensor(np.array(observations), dtype=torch.float32),
            torch.tensor(np.array(actions), dtype=torch.float32))


def main():
    torch.manual_seed(0)
    observations, actions = collect_examples()
    print(f"collected {len(observations)} examples")

    policy = DrivingPolicy()
    optimizer = torch.optim.Adam(policy.parameters(), lr=0.005)
    loss_function = nn.MSELoss()
    for epoch in range(1, EPOCHS + 1):
        loss = loss_function(policy(observations), actions)
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if epoch == 1 or epoch % 50 == 0:
            print(f"epoch {epoch}: error {loss.item():.4f}")

    MODEL_FILE.parent.mkdir(exist_ok=True)
    save_policy(policy, MODEL_FILE)
    print(f"saved {MODEL_FILE.name}")


if __name__ == "__main__":
    main()
