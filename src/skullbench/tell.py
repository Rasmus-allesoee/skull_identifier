"""Words for a table of answers. Mean recall over species, its interval and a test on the photographs that changed."""

from collections import defaultdict
from math import comb

import numpy as np

from skullbench.sides import FEW


def groups(table, field="hit"):
    """{species: list of 0 and 1}."""
    out = defaultdict(list)
    for r in table:
        out[r["truth"]].append(int(r[field]))
    return out


def mean_of(found, least=FEW):
    values = [np.mean(v) for v in found.values() if len(v) >= least]
    return float(np.mean(values)) if values else float("nan")


def interval(parts, rng, least=FEW, draws=4000):
    """Resample inside every species that counts, then average the views. Works on differences between two arms too."""
    held = [[np.array(v) for v in g.values() if len(v) >= least] for g in parts]
    held = [g for g in held if g]
    means = [
        np.mean([np.mean([rng.choice(v, len(v)).mean() for v in g]) for g in held])
        for _ in range(draws)
    ]
    return [float(v) for v in np.percentile(means, [2.5, 97.5])]


def sign(better, worse):
    """Two-sided sign test on the photographs that changed."""
    n, k = better + worse, max(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n) if n else 1.0
