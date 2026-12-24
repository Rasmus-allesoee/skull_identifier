"""Every untrained encoder and every tuned run on the same development photographs, as one table.

arms17.py [--write]. Reads the check files that the runs brought back. Skulls that a teaching finder also posted are left out.
"""

import sys
from pathlib import Path

import numpy as np
from read17 import finds, load

from skullbench import wide
from skullbench.common import write
from skullid.species import SPECIES, family

RUNS = Path("runs/E017")
TUNED = {
    "tune-huge": "BioCLIP 2.5, short, reviewed photographs only",
    "tune-a": "BioCLIP 2.5, long, museum crops with cards",
    "tune-b": "BioCLIP 2 at 336 pixels, long, museum crops with cards",
    "tune-c": "BioCLIP 2.5, long, clean crops",
    "tune-d": "as tune-c at 336 pixels",
    "tune-e": "as tune-c, scarce species drawn more often",
    "tune-g": "as tune-c, without unreviewed museum photographs",
}


def line(arm, what, found):
    mine, families = finds(found), {k: family(k) for k in SPECIES}
    column = lambda k: [r[k] for r in mine]  # noqa: E731
    score = wide.tally(column("label"), column("view"), column("guess"), families)
    margin = np.quantile([r["other"] - r["score"] for r in mine], 0.9)
    away = [r["other"] - r["score"] > margin for r in found if r["label"] not in SPECIES]
    fox = [r["guess"] == r["label"] for r in mine if r["label"] == "Vulpes vulpes"]
    row = dict(arm=arm, what=what, photographs=len(mine)) | {k.replace(" ", "_"): v for k, v in score.items()}
    return row | dict(foxes=sum(fox), of_foxes=len(fox), strangers_refused=sum(away), of_strangers=len(away))


if __name__ == "__main__":
    table = []
    for name in ("bioclip2-224", "bioclip2-336", "bioclip25-224", "bioclip25-336"):
        for teaches in ("reviewed", "finds", "everything"):
            table.append(line(f"untrained {name}", f"taught by {teaches}", load(RUNS / "frozen-all", f"check-{name}-{teaches}.npz")))
    for run, what in TUNED.items():
        # The short run is older than the split, so score17 refitted it.
        file = "check-tuned-1.0.npz" if run == "tune-huge" else "check-1.0.npz"
        table.append(line(run, what, load(RUNS / run, file)))
    for r in table:
        print(f"{r['arm']:24}{r['what']:56}", *(f"{100 * r[k]:.1f}" for k in ("below", "above", "side", "mean", "family")),
              f"{r['right']}/{r['photographs']} foxes {r['foxes']}/{r['of_foxes']} strangers {r['strangers_refused']}/{r['of_strangers']}")
    if "--write" in sys.argv:
        Path("results/E017").mkdir(parents=True, exist_ok=True)
        write("results/E017/development.csv", table)
