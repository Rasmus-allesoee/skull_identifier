"""The margin above which a skull counts as another mammal, for the northern list that is used when no place is given. As in freeze18.py of E018, for an arm of thin.py.

At most a tenth of the listed development finds may be turned away. Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/north.py FOLDER ARM@FEW...
"""

import json
import sys
from pathlib import Path

import numpy as np
from mistakes import FEW, Bench

from skullid.evidence import OTHER, guarded
from skullid.species import SPECIES
from skullid.worlds import added

COST = 0.1


def scores(folder, arm):
    """One score per listed name for the pair, and one for all other names together."""
    arm, _, few = arm.partition("@")
    few, both = int(few or FEW), []
    for run in ("free-a", "grey"):
        with np.load(Path(folder) / f"{arm}-{run}.npz") as z:
            names, s = np.array([str(k) for k in z["names"]]), z["scores"].astype(float)
        inside = np.isin(names, list(SPECIES))
        both.append(
            (names[inside], np.column_stack([s[:, inside], added(s[:, ~inside], 16.0)]))
        )
    names, finds = (
        [*both[0][0], OTHER],
        json.loads((Path(folder) / f"{arm}-grey-finds.json").read_text()),
    )
    thin = {k for k in names if k != OTHER and finds.get(k, 0) < few}
    found = [
        guarded(dict(zip(names, a, strict=True)), dict(zip(names, b, strict=True)), thin)
        for a, b in zip(both[0][1], both[1][1], strict=True)
    ]
    return np.array(names[:-1]), np.array([[f[k] for k in names] for f in found]), thin


def main(folder, *arms):
    b = Bench()
    listed = b.finds & np.isin(b.truth, list(SPECIES))
    away = ~np.isin(b.truth, list(SPECIES))
    for arm in arms:
        names, s, thin = scores(folder, arm)
        lead = s[:, -1] - s[:, :-1].max(1)
        margin = -float(np.quantile(lead[listed], 1 - COST))
        print(
            arm, "margin", round(margin, 5), "| listed right", int((names[s[:, :-1].argmax(1)] == b.truth)[listed].sum()), "of", int(listed.sum()),
            "| others refused", int((lead[away] + margin > 0).sum()), "of", int(away.sum()), "| colour silent about", sorted(thin),
        )  # fmt: skip


if __name__ == "__main__":
    main(*sys.argv[1:])
