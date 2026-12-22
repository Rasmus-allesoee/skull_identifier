"""Suppress embedding directions that vary without the species changing.

Fit on several renderings of each reference skull. Directions in which one skull moves
between photographic styles, or skulls of one species differ from each other, are
scaled down. What separates species then dominates cosine similarity.
"""

import numpy as np


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def fit(views, labels, shrinkage):
    """views is skulls x renderings x features. Returns the centre and the transform."""
    x = unit(np.asarray(views, dtype=np.float64))
    labels = np.asarray(labels)
    if x.ndim != 3 or len(x) != len(labels) or not 0 < shrinkage <= 1:
        raise ValueError("Need skulls x renderings x features and shrinkage in (0, 1]")
    skulls = x.mean(1)
    names = sorted(set(labels))
    species = np.stack([skulls[labels == k].mean(0) for k in names])
    style = (x - skulls[:, None]).reshape(-1, x.shape[-1])
    inside = skulls - species[[names.index(k) for k in labels]]
    scatter = style.T @ style / max(len(style) - len(skulls), 1)
    scatter += inside.T @ inside / max(len(skulls) - len(names), 1)
    size = len(scatter)
    scatter = (1 - shrinkage) * scatter + shrinkage * np.trace(scatter) / size * np.eye(size)
    values, vectors = np.linalg.eigh(scatter)
    transform = (vectors / np.sqrt(values)) @ vectors.T
    return species.mean(0), transform / np.linalg.norm(transform, 2)


def apply(model, x):
    centre, transform = model
    return unit((unit(np.asarray(x, dtype=np.float64)) - centre) @ transform)
