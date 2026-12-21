"""Exploratory one-example-per-class comparison on the same nine labels."""

import math
from collections import defaultdict
from statistics import mean

from panel6 import RESULTS, write
from score6 import load_features, protocols

from skullid.prototypes import unit


def expected_hit(truth, scores):
    """Average over independently choosing one training specimen per label.

    Conditional on a true-class draw, it must beat each other class draw.
    Multiply the independent win fractions, with alphabetical score ties.
    """
    return mean(
        math.prod(
            mean((-s, truth) < (-v, other) for v in values)
            for other, values in scores.items()
            if other != truth
        )
        for s in scores[truth]
    )


def compare(rows, features, split, method):
    unit_vectors = {r["group"]: unit(features[r["group"]][method]) for r in rows}
    by_label = defaultdict(list)
    for query in rows:
        scores = defaultdict(list)
        for r in rows:
            if r[split] != query[split]:
                scores[r["label"]].append(
                    math.sumprod(unit_vectors[query["group"]], unit_vectors[r["group"]])
                )
        if len(scores) != len({r["label"] for r in rows}):
            raise ValueError("Incomplete class coverage")
        by_label[query["label"]].append(expected_hit(query["label"], scores))
    return dict(
        expected_accuracy=round(mean(v for values in by_label.values() for v in values), 5),
        expected_macro=round(mean(mean(values) for values in by_label.values()), 5),
    )


if __name__ == "__main__":
    panel, features = load_features()
    write(
        RESULTS / "one_shot.csv",
        [
            dict(protocol=name, method=method, **compare(rows, features, split, method))
            for name, rows, split in protocols(panel)
            if name in ("shared", "transfer")
            for method in ("crop", "background")
        ],
    )
