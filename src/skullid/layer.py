"""A small trained layer on frozen image vectors, started from the species averages.

Softmax regression whose penalty pulls the weights back to the averages instead of to zero. A
strong penalty therefore gives the averages themselves and a weak one trusts the examples.
"""

import numpy as np

LEAST = 50  # rounds before a layer may stop. Among thousands of classes the first steps are so small that they look like the end


def softmax(a):
    a = np.exp(a - a.max(1, keepdims=True))
    return a / a.sum(1, keepdims=True)


def train(z, target, weight, start, amount, rounds=300, tolerance=1e-5):
    """Fit weights and offsets. target holds class numbers, start is classes x features.

    weight says how much each example counts and should sum to one. amount is one strength for all
    classes or one per class, so that well covered classes may move further from their average.
    """
    z, start = np.asarray(z, np.float32), np.asarray(start, np.float32)
    weight = np.asarray(weight, np.float32)[:, None]
    truth = np.zeros((len(z), len(start)), np.float32)
    truth[np.arange(len(z)), target] = 1
    # The largest curvature of the loss sets a step that always goes downhill.
    probe = np.ones(z.shape[1], np.float32) / np.sqrt(z.shape[1])
    for _ in range(20):
        probe = z.T @ (weight[:, 0] * (z @ probe))
        size = float(np.linalg.norm(probe))
        probe /= size
    amount = np.broadcast_to(np.asarray(amount, np.float32), len(start))[:, None]
    rate = 1 / (0.5 * (size + 1) + float(amount.max()))
    w, b = start.copy(), np.zeros(len(start), np.float32)
    ahead, above, speed = w, b, 1.0
    for done in range(rounds):
        gap = weight * (softmax(z @ ahead.T + above) - truth)
        new = ahead - rate * (gap.T @ z + amount * (ahead - start))
        low = above - rate * gap.sum(0)
        faster = (1 + np.sqrt(1 + 4 * speed**2)) / 2
        push = (speed - 1) / faster
        moved = float(np.abs(new - w).max())
        ahead, above = new + push * (new - w), low + push * (low - b)
        w, b, speed = new, low, faster
        if done >= LEAST and moved < tolerance * max(float(np.abs(w).max()), 1e-9):
            break
    return w, b


def balanced(labels, groups=None):
    """Example weights that sum to one, with species equal and worlds equal within a species."""
    labels = np.asarray(labels)
    groups = np.zeros(len(labels), int) if groups is None else np.asarray(groups)
    out = np.zeros(len(labels))
    names = np.unique(labels)
    for k in names:
        inside = np.unique(groups[labels == k])
        for g in inside:
            mine = (labels == k) & (groups == g)
            out[mine] = 1 / (len(names) * len(inside) * mine.sum())
    return out
