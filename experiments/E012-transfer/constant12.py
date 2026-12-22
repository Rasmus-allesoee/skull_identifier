"""Can an encoder separate squirrel species when photographic style is constant?

Leave one skull out inside one source, plantain against slender squirrel, with equal
reference depth. Chance is 50%. Exploratory diagnosis, not part of the choice.
"""

import sys
from collections import defaultdict
from itertools import combinations
from statistics import mean

import numpy as np

from skullbench import sets
from skullbench.common import write
from skullbench.features import BANK, INPUTS, PANEL, cache, vectors
from skullid.encoders import SPECS

PAIR = ("Callosciurus notatus", "Sundasciurus tenuis")
DEPTH = 5


def separate(records, features, methods=INPUTS):
    """Exact mean over all equal-depth reference subsets, vectorised for two labels."""
    hits = defaultdict(list)
    for m in methods:
        x = np.array([features[r["key"]][m] for r in records])
        x /= np.linalg.norm(x, axis=1, keepdims=True)
        for i, r in enumerate(records):
            scores = {}
            for k in PAIR:
                pool = [j for j, q in enumerate(records) if q["label"] == k and j != i]
                centres = x[np.array(list(combinations(pool, DEPTH)))].sum(1)
                centres /= np.linalg.norm(centres, axis=1, keepdims=True)
                scores[k] = np.sort(centres @ x[i])
            other = next(k for k in PAIR if k != r["label"])
            wins = np.searchsorted(scores[other], scores[r["label"]]) / len(scores[other])
            hits[m, r["label"]].append(float(wins.mean()))
    return hits


if __name__ == "__main__":
    out = []
    for encoder in SPECS:
        for name, source in ((BANK, None), (PANEL, "USNM")):
            if not cache(encoder, name).exists():
                continue
            records = [r for r in sets.load(name)[0] if r["label"] in PAIR]
            records = [r for r in records if source in (None, r.get("source"))]
            features = vectors(encoder, name)
            if not all(r["key"] in features for r in records):
                continue
            hits = separate(records, features)
            for m in INPUTS:
                a, b = (hits[m, k] for k in PAIR)
                where = source or "Naturalis"
                out.append(
                    dict(
                        encoder=encoder,
                        input=m,
                        source=where,
                        plantain=mean(a),
                        slender=mean(b),
                        balanced=(mean(a) + mean(b)) / 2,
                    )
                )
                print(*(round(v, 2) if isinstance(v, float) else v for v in out[-1].values()))
    if "--write" in sys.argv:
        write("results/E012/constant-style.csv", out)
