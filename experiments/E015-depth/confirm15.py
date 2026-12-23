"""The single confirmation. Every arm names each unseen skull once.

confirm15.py. Refuses to run without a committed frozen.json, or a second time. The arms are the
E014 model as shipped, the E014 recipe with the new references, and the frozen setting. A
fourth arm measures the "another mammal" class, which development did not adopt.
"""

import json
import math
import subprocess
from pathlib import Path

import numpy as np
from build15 import CHOSEN, fitted
from build15 import settings as settings_of
from mix15 import E014, ENOUGH, RESULTS, everything

from skullbench import sets
from skullbench.common import write
from skullbench.features import DEEP_TEST, ENDS, OUTSIDE_TEST, vectors
from skullbench.north import THIRTY as SPECIES
from skullbench.north import macro, tally
from skullid import worlds
from skullid.evidence import OTHER
from skullid.identify import answer, load
from skullid.species import family
from skullid.whiten import unit

OUT = RESULTS / "confirmation.csv"
SHIPPED = Path("runs/models/north-30-E014.npz")


def committed(path):
    """The freeze must be in Git, unchanged, before anything is scored."""
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path)]).returncode == 0
    known = subprocess.run(["git", "ls-files", "--error-unmatch", str(path)], capture_output=True)
    return clean and known.returncode == 0


def unseen(name):
    rows, whole, near = sets.load(name)[0], vectors("bioclip2", name), vectors("bioclip2", name, True)
    x = unit(np.array([whole[r["key"]]["rgb"] for r in rows]))
    return rows, worlds.blend(x, [np.array([near[r["key"]][m] for r in rows]) for m in ENDS])


def wilson(hits, n, z=1.96):
    middle = (hits + z * z / 2) / (n + z * z)
    half = z * math.sqrt(hits * (n - hits) / n + z * z / 4) / (n + z * z)
    return middle - half, middle + half


def arms():
    frozen, data = json.loads(CHOSEN.read_text()), everything()
    plain = E014 | dict(teach=False, layer=None, margin=0.0)
    class_too = plain | frozen["also_measured"][OTHER]
    return {
        "E014": load(SHIPPED),
        "E014 deep": (fitted(data, plain), settings_of(data, plain)),
        "E015": (fitted(data, frozen), settings_of(data, frozen)),
        "E014 deep, " + OTHER: (fitted(data, class_too), settings_of(data, class_too)),
    }, {r["label"] for r in data.strangers}


if __name__ == "__main__":
    if not committed(CHOSEN) or OUT.exists():
        raise SystemExit("Freeze first, and confirm only once")
    models, taught = arms()
    table = []
    for arm, (model, how) in models.items():
        for name in (DEEP_TEST, OUTSIDE_TEST):
            for r, x in zip(*unseen(name), strict=True):
                found, truth = answer(model, how, x), r["label"]
                guess, share = found.species[0]
                kin = truth in SPECIES and family(guess) == family(truth)
                row = dict(arm=arm, key=r["key"], quality=r["quality"], truth=truth, guess=guess)
                row |= dict(hit=int(guess == truth), family=int(kin), second=found.species[1][0])
                row |= dict(share=share, other=found.other, fit=found.fit, named=int(found.listed))
                table.append(row | dict(listed=int(truth in SPECIES), taught=int(truth in taught)))
    write(OUT, table)
    for arm in models:
        mine = [r for r in table if r["arm"] == arm and r["listed"]]
        hit, kin, false = tally([dict(label=r["truth"]) for r in mine], [r["guess"] for r in mine])
        away = [r for r in table if r["arm"] == arm and not r["listed"]]
        print(arm, f"species {macro(hit, ENOUGH):.3f} family {macro(kin, ENOUGH):.3f}",
              "hits", sum(r["hit"] for r in mine), "of", len(mine),
              [round(v, 3) for v in wilson(sum(r["hit"] for r in mine), len(mine))],
              "turned away", sum(not r["named"] for r in mine), false.most_common(5))
        for k in sorted(hit):
            print(f"  {k:26}{sum(hit[k])}/{len(hit[k])} family {sum(kin[k])}/{len(kin[k])}")
        for word, flag in (("taught", 1), ("unknown", 0)):
            part = [r for r in away if r["taught"] == flag]
            print("  strangers", word, sum(r["named"] for r in part), "named of", len(part))
