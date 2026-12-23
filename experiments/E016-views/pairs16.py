"""What a second view of the same skull adds, on stored development scores.

pairs16.py NAME... [--write]. NAME is a file in runs/E016/scores, such as bioclip2.bas.sides_layer. The same
first photograph is named alone and then together with another one of the same skull. Scores are averaged,
which multiplies the probabilities and then takes their root.
"""

import pickle
import sys
from collections import defaultdict
from statistics import mean

import numpy as np
from mix16 import RESULTS, kin, photos, stored

from skullbench.common import write
from skullbench.sides import SIDES


def together(rows):
    """Join the scores of several photographs of one skull."""
    return np.mean(rows, 0)


def skulls(data):
    """{skull: {side: row}} for finds with more than one view."""
    found = defaultdict(dict)
    for i in np.flatnonzero(data.worlds == "finds"):
        found[data.skulls[i]][data.sides[i]] = i
    return {k: v for k, v in found.items() if len(v) > 1}


def table(names, labels, scores, groups):
    """One row per first and second view, and one for skulls with all three."""
    hit = lambda s, i: names[int(np.argmax(s))] == labels[i]  # noqa: E731
    near = lambda s, i: kin(names[int(np.argmax(s))]) == kin(labels[i])  # noqa: E731
    out = []
    for a in SIDES:
        for b in SIDES:
            mine = [(v[a], v[b]) for v in groups.values() if a in v and b in v]
            if a == b or not mine:
                continue
            alone = [hit(scores[i], i) for i, _ in mine]
            both = [hit(together([scores[i], scores[j]]), i) for i, j in mine]
            row = dict(first=a, second=b, skulls=len(mine), alone=mean(alone), together=mean(both))
            row |= dict(won=sum(y and not x for x, y in zip(alone, both, strict=True)))
            row |= dict(lost=sum(x and not y for x, y in zip(alone, both, strict=True)))
            row |= dict(family_alone=mean(near(scores[i], i) for i, _ in mine))
            row |= dict(
                family_together=mean(near(together([scores[i], scores[j]]), i) for i, j in mine)
            )
            out.append(row)
    full = [v for v in groups.values() if len(v) == 3]
    for a in SIDES if full else ():
        alone = [hit(scores[v[a]], v[a]) for v in full]
        every = [hit(together([scores[i] for i in v.values()]), v[a]) for v in full]
        row = dict(first=a, second="both others", skulls=len(full), alone=mean(alone), together=mean(every))
        row |= dict(won=sum(y and not x for x, y in zip(alone, every, strict=True)))
        row |= dict(lost=sum(x and not y for x, y in zip(alone, every, strict=True)))
        row |= dict(family_alone=mean(near(scores[v[a]], v[a]) for v in full))
        row |= dict(family_together=mean(near(together([scores[i] for i in v.values()]), v[a]) for v in full))
        out.append(row)
    return out


if __name__ == "__main__":
    data, everything = photos(close=()) if "none" in sys.argv[1] else photos(), []
    for name in [a for a in sys.argv[1:] if not a.startswith("--")]:
        with stored(name).open("rb") as h:
            scores = pickle.load(h)["free"]
        for row in table(data.names, data.labels, scores, skulls(data)):
            everything.append(dict(arm=name) | row)
            print(name, {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()})
    if "--write" in sys.argv:
        write(RESULTS / "second-view.csv", everything)
