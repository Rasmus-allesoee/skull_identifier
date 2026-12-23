"""The single confirmation. Names every unseen skull once and writes the result.

confirm14.py. Refuses to run without a committed frozen.json, or a second time.
"""

import math
import subprocess

import numpy as np
from build14 import fitted
from mix14 import (
    CHOSEN,
    FROZEN,
    RELATIVES,
    RESULTS,
    Data,
    chosen,
    confidence,
    macro,
    posterior,
    tally,
)

from skullbench import sets
from skullbench.common import write
from skullbench.features import ENDS, NORTH_TEST, STRANGERS_TEST, vectors
from skullbench.north import THIRTY as SPECIES
from skullid import worlds
from skullid.species import family
from skullid.whiten import unit

OUT = RESULTS / "confirmation.csv"


def wilson(hits, n, z=1.96):
    middle = (hits + z * z / 2) / (n + z * z)
    half = z * math.sqrt(hits * (n - hits) / n + z * z / 4) / (n + z * z)
    return middle - half, middle + half


def committed(path):
    """The freeze must be in Git, unchanged, before anything is scored."""
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path)]).returncode == 0
    known = subprocess.run(["git", "ls-files", "--error-unmatch", str(path)], capture_output=True)
    return clean and known.returncode == 0


def load(name, close):
    rows, found = sets.load(name)[0], vectors("bioclip2", name)
    whole = unit(np.array([found[r["key"]]["rgb"] for r in rows]))
    if not close:
        return rows, whole
    near = vectors("bioclip2", name, True)
    return rows, worlds.blend(whole, [np.array([near[r["key"]][m] for r in rows]) for m in ENDS])


if __name__ == "__main__":
    if not committed(CHOSEN) or OUT.exists():
        raise SystemExit("Freeze first, and confirm only once")
    setting, frozen = chosen()
    old = dict(close=False, mode="frozen", limit=None, shrinkage=FROZEN["shrinkage"])
    models = {n: fitted(Data(close=how["close"]), how) for n, how in (("E014", setting), ("E013", old))}
    table = []
    for name in (NORTH_TEST, STRANGERS_TEST):
        for arm, close in (("E014", setting["close"]), ("E013", False)):
            rows, x = load(name, close)
            names, scores = models[arm]["names"], worlds.scores(models[arm], x)
            sure = confidence(scores, frozen["sharpness"])[frozen["refusal"]]
            share = posterior(scores, frozen["sharpness"])
            for r, s, fit, p in zip(rows, scores, sure, share, strict=True):
                guess, truth = str(names[s.argmax()]), r["label"]
                kin = family(truth) if truth in SPECIES else RELATIVES.get(truth, "")
                order = names[np.argsort(-s)]
                row = dict(arm=arm, key=r["key"], kind=r["kind"], quality=r["quality"], truth=truth)
                row |= dict(guess=guess, hit=int(guess == truth), family=int(family(guess) == kin))
                row |= dict(second=str(order[1]), share=float(p.max()), fit=float(fit))
                table.append(row | dict(accepted=int(fit >= frozen["threshold"])))
    write(OUT, table)
    for arm in ("E014", "E013"):
        mine = [r for r in table if r["arm"] == arm and r["truth"] in SPECIES]
        finds = [r for r in mine if r["kind"] == "field"]
        rows = [dict(label=r["truth"]) for r in finds]
        hit, kin, false = tally(rows, [r["guess"] for r in finds])
        print(arm, f"species {macro(hit):.3f} family {macro(kin):.3f}", false.most_common(5))
        for k in sorted(hit):
            print(f"  {k:26}{sum(hit[k])}/{len(hit[k])} family {sum(kin[k])}/{len(kin[k])}")
        n, good = len(finds), sum(r["hit"] for r in finds)
        print("  all finds", good, "of", n, "95%", [round(v, 3) for v in wilson(good, n)])
