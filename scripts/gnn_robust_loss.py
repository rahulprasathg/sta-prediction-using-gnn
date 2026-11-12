"""Huber loss with a fixed 100 ps transition, in standardized target space."""
import math
import torch

def timing_huber(error, target_scale):
    if not math.isfinite(target_scale) or target_scale <= 0:
        raise ValueError("target_scale must be finite and positive")
    beta = 0.1 / target_scale
    # Match the old MSE curvature for errors <= 100 ps; cap outlier gradients.
    magnitude = error.abs()
    return torch.where(magnitude <= beta, error.square(),
                       2 * beta * magnitude - beta ** 2)
