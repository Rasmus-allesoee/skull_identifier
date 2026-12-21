"""Cosine classifier for small frozen feature sets."""

import math
from collections import defaultdict


def unit(vector):
    length = math.hypot(*vector)
    if not length or not math.isfinite(length):
        raise ValueError("Nonzero finite vector required")
    return tuple(x / length for x in vector)


def fit(examples):
    groups = defaultdict(list)
    for label, vector in examples:
        groups[label].append(unit(vector))
    if not groups:
        raise ValueError("No training examples")
    return {
        label: unit([math.fsum(col) for col in zip(*vectors, strict=True)])
        for label, vectors in groups.items()
    }


def rank(prototypes, vector):
    query = unit(vector)
    scores = {name: math.sumprod(query, center) for name, center in prototypes.items()}
    return sorted(scores, key=lambda name: (-scores[name], name))
