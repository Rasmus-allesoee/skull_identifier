"""The single confirmation. Every arm names each unseen photograph once, then each skull as a whole.

confirm16.py [--rehearse]. Refuses to run without a committed frozen.json, or a second time. The arms are
the E015 model as shipped, the E015 recipe on all palates of now, one shared model before the
repairs for foxes, and the frozen setting. A rehearsal takes reference skulls instead and writes
nothing into results.
"""

import json
import math
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from build16 import CHOSEN, fitted
from build16 import settings as settings_of
from choose16 import NAMES
from mix16 import AMOUNT, RESULTS, SHARP, THIRTY, kin, photos

from skullbench import features as f
from skullbench import sets, sides
from skullbench.common import write
from skullid import worlds
from skullid.identify import answer, load
from skullid.whiten import unit

ONE, JOINT = RESULTS / "confirmation.csv", RESULTS / "confirmation-skulls.csv"
SHIPPED = Path("runs/models/north-30.npz")


def committed(path):
    """The freeze must be in Git, unchanged, before anything is scored."""
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path)]).returncode == 0
    known = subprocess.run(["git", "ls-files", "--error-unmatch", str(path)], capture_output=True)
    return clean and known.returncode == 0


def unseen(name, only=None):
    rows, whole, near = sets.load(name)[0], f.vectors("bioclip2", name), f.vectors("bioclip2", name, True)
    rows = rows if only is None else rows[-only:]  # neighbours, so that skulls keep their views
    x = unit(np.array([whole[r["key"]]["rgb"] for r in rows]))
    return rows, worlds.blend(x, [np.array([near[r["key"]][m] for r in rows]) for m in f.ENDS])


def simple(data, train, by, amount):
    """An arm of the main comparison, fitted on everything it may use. It never refuses."""
    ready = sides.layered(sides.prepare(data, train, by), amount, SHARP)
    return sides.export(ready), dict(sharpness=SHARP, threshold=-9.0, refusal="similarity")


def arms():
    """{arm: (fitted, settings)} and the outside species that teach."""
    frozen, old, new = json.loads(CHOSEN.read_text()), photos(names=THIRTY), photos(names=NAMES)
    return {
        "E015 shipped": load(SHIPPED),
        "E015 recipe, all palates": simple(old, old.sides == "below", "species", AMOUNT),
        "one model, before the repairs": simple(new, np.ones(len(new.rows), bool), "side", AMOUNT),
        "E016": (fitted(new, frozen), settings_of(new, frozen)),
    }, {r["label"] for r in new.strangers}


def verdict(found, truth):
    """What an answer says about one skull, in a form that a table can hold."""
    guess, share = found.species[0]
    listed = truth in NAMES
    row = dict(truth=truth, guess=guess, hit=int(guess == truth))
    row |= dict(family=int(listed and kin(guess) == kin(truth)), second=found.species[1][0])
    row |= dict(share=share, other=found.other, named=int(found.listed), listed=int(listed))
    return row


def wilson(hits, n, z=1.96):
    middle = (hits + z * z / 2) / (n + z * z)
    half = z * math.sqrt(hits * (n - hits) / n + z * z / 4) / (n + z * z)
    return middle - half, middle + half


if __name__ == "__main__":
    rehearse = "--rehearse" in sys.argv
    if not rehearse and (not committed(CHOSEN) or ONE.exists()):
        raise SystemExit("Freeze first, and confirm only once")
    models, taught = arms()
    wanted = (f.VIEWS, f.VIEWS_OUTSIDE) if rehearse else (f.VIEWS_TEST, f.VIEWS_STRANGERS)
    one, joint = [], []
    for name in wanted:
        rows, x = unseen(name, 60 if rehearse else None)
        skulls = defaultdict(list)
        for i, r in enumerate(rows):
            skulls[sides.skull(r)].append(i)
        for arm, (model, how) in models.items():
            for r, v in zip(rows, x, strict=True):
                found = answer(model, how, v)
                row = dict(arm=arm, key=r["key"], skull=r["key"][:-1], view=r["view"], quality=r["quality"])
                row |= verdict(found, r["label"]) | dict(taught=int(r["label"] in taught))
                one.append(row | dict(seen=found.sides[0] if found.sides else ""))
            for at in skulls.values():
                if len(at) < 2:
                    continue
                views = [rows[i]["view"] for i in at]
                groups = [at, *([a, b] for n, a in enumerate(at) for b in at[n + 1 :])] if len(at) > 2 else [at]
                for some in groups:
                    r = rows[some[0]]
                    row = dict(arm=arm, skull=r["key"][:-1], views=" + ".join(rows[i]["view"] for i in some))
                    row |= dict(all_views=int(len(some) == len(views)))
                    row |= verdict(answer(model, how, x[some]), r["label"])
                    joint.append(row | dict(taught=int(r["label"] in taught)))
    if not rehearse:
        write(ONE, one)
        write(JOINT, joint)
    for arm in models:
        mine = [r for r in one if r["arm"] == arm and r["listed"]]
        for v in sides.SIDES:
            some = [r["hit"] for r in mine if r["view"] == v]
            low, high = wilson(sum(some), len(some))
            print(f"{arm:32}{v:6} {sum(some)}/{len(some)} photographs, {low:.2f} to {high:.2f}")
        away = [r for r in one if r["arm"] == arm and not r["listed"]]
        print(f"{'':32}strangers named {sum(r['named'] for r in away)} of {len(away)},",
              f"listed turned away {sum(not r['named'] for r in mine)} of {len(mine)}, joint",
              sum(r["hit"] for r in joint if r["arm"] == arm and r["listed"] and r["all_views"]), "of",
              sum(1 for r in joint if r["arm"] == arm and r["listed"] and r["all_views"]))
