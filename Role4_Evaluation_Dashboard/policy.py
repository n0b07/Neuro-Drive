import torch
from torch import nn


class DrivingPolicy(nn.Module):
    """Small neural network: 7 observations in, steering and throttle out."""

    def __init__(self):
        super().__init__()
        self.layers = nn.Sequential(
            nn.Linear(7, 32),
            nn.Tanh(),
            nn.Linear(32, 32),
            nn.Tanh(),
            nn.Linear(32, 2),
            nn.Tanh(),  # keeps both actions between -1 and 1
        )

    def forward(self, observations):
        return self.layers(observations)

    def act(self, observation):
        """Choose the action for one observation from the environment."""
        with torch.no_grad():  # only driving, so no gradients are needed
            return self(torch.as_tensor(observation, dtype=torch.float32)).numpy()


def save_policy(policy, path):
    torch.save(policy.state_dict(), path)


def load_policy(path):
    policy = DrivingPolicy()
    policy.load_state_dict(torch.load(path, weights_only=True))
    policy.eval()
    return policy
