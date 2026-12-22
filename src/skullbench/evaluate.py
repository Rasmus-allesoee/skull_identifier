"""Exact balanced-subset evaluation of cosine prototypes. The one shared evaluator.

Records are dicts with key, label and collection. Features map key to method to
vector. Every query sees the average over all uniform training subsets of the
requested depth, so results carry no sampling noise from the choice of examples.
"""

import math
from bisect import bisect_left, bisect_right
from collections import Counter
from itertools import combinations
from statistics import mean

from skullid.prototypes import fit, unit


def winners(draws):
    """Integrate over independent uniform subset draws, with lexical ties."""
    ordered = {label: sorted(values) for label, values in draws.items()}
    result = {}
    for label, values in draws.items():
        # A tie counts as a win only for the alphabetically earlier label.
        rivals = [
            (v, bisect_right if label < other else bisect_left)
            for other, v in ordered.items()
            if other != label
        ]
        result[label] = mean(
            math.prod(beaten(v, s) / len(v) for v, beaten in rivals) for s in values
        )
    if not math.isclose(sum(result.values()), 1):
        raise ValueError("Invalid winner mass")
    return result


def compare(train, test, features, depth, methods=("crop",), *, candidates=None):
    """Transfer between collections. Yields method, query record, label distribution."""
    if {r["collection"] for r in train} & {r["collection"] for r in test}:
        raise ValueError("Overlapping train and test")
    yield from compare_groups(train, test, features, depth, methods, candidates=candidates)


def compare_groups(train, test, features, depth, methods, *, candidates):
    """Allow mixed collections only for an explicitly group-held-out protocol."""
    keys = [r["key"] for r in train + test]
    if len(set(keys)) != len(keys):
        raise ValueError("Overlapping train and test or repeated specimen")
    observed = {r["label"] for r in test}
    labels = sorted(observed if candidates is None else candidates)
    if not observed or not observed.issubset(labels) or len(labels) != len(set(labels)):
        raise ValueError("Invalid target or candidate labels")
    counts = Counter(r["label"] for r in train)
    if set(counts) != set(labels) or (depth and min(counts.values()) < depth):
        raise ValueError("Unmatched classes")
    majority = labels[0] if depth else min(labels, key=lambda k: (-counts[k], k))
    for method in methods:
        prototypes = {}
        if method != "majority":
            for label in labels:
                pool = [r["key"] for r in train if r["label"] == label]
                prototypes[label] = [
                    fit((label, features[k][method]) for k in subset)[label]
                    for subset in combinations(pool, depth or len(pool))
                ]
        for r in test:
            if method == "majority":
                dist = {label: float(label == majority) for label in labels}
            else:
                q = unit(features[r["key"]][method])
                dist = winners(
                    {
                        k: [math.sumprod(q, p) for p in choices]
                        for k, choices in prototypes.items()
                    }
                )
            yield method, r, dist
