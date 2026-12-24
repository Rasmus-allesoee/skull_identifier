"""The single confirmation of E017. Every arm names each locked photograph once, then each skull as a whole.

confirm17.py [--rehearse]. Refuses to run without a committed frozen.json, or a second time. The arms are the E016 model as
shipped, the best untrained encoder with the same teaching photographs, and the frozen setting. A rehearsal names development
finders instead, by models that never saw them, and writes nothing into results.
"""

import json
import math
import subprocess
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from final17 import FROZEN, RECIPE, fitted, outside, pairs, run
from freeze17 import LISTED, STRANGERS
from places17 import shared

from skullbench import sets, wide
from skullbench.common import write
from skullbench.sides import SIDES
from skullid.identify import answer, load
from skullid.species import SPECIES, family

RESULTS = Path("results/E017")
ONE, JOINT = RESULTS / "confirmation.csv", RESULTS / "confirmation-skulls.csv"
AGAIN = ("views-confirmation-v1", "views-strangers-v1")
ARMS = ("E017", "untrained")
OLD = Path("runs/E017/frozen-all")  # holds the locked photographs as the encoder of E016 sees them
SHIPPED = Path("runs/models/north-33.npz")


def committed(path):
    """The freeze must be in Git, unchanged, before anything is scored."""
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path)]).returncode == 0
    known = subprocess.run(["git", "ls-files", "--error-unmatch", str(path)], capture_output=True)
    return clean and known.returncode == 0


def locked(folder, stem):
    """{set/key: vector} of the locked photographs that a run described without knowing their names."""
    names = json.loads((Path(folder) / "later.json").read_text())
    return dict(zip(names, np.load(Path(folder) / f"{stem}-later.npy").astype(np.float32), strict=True))


def arm(setting, rehearse):
    """(model, settings, vectors by photograph). In a rehearsal the development finders stay out of the model."""
    folder, stem = setting["folder"], setting["vectors"]
    table, x = run(folder, stem)
    teach = np.array([r["role"] == "teach" for r in table])
    use = wide.share(table, RECIPE["most"]) & (teach if rehearse else True)
    model = fitted(table, x, use)
    how = {k: setting[k] for k in ("sharpness", "agreement", "margin")} | dict(threshold=-9.0, refusal="similarity")
    vectors = {r["name"]: v for r, v in zip(table, x, strict=True)} if rehearse else locked(folder, stem)
    return model, how | dict(outside=outside(model)), vectors


def unseen(rehearse, folder):
    """{set: rows} with a name, a skull, a view and the truth. Skulls that somebody else also posted are left out."""
    twice = shared()
    if rehearse:
        table, _ = run(folder["folder"], folder["vectors"])
        mine = [r for r in table if r["role"] == "check" and r["world"] == "finds" and r["name"] not in twice]
        skull = {i: i for i in range(len(mine))}
        for a, b in pairs(mine):
            skull[b] = skull[a]
        return dict(development=[dict(r, at=r["name"], skull=str(skull[i]), quality="") for i, r in enumerate(mine)])
    return {
        name: [
            dict(r, at=f"{name}/{r['key']}.jpg", skull=r["key"][:-1])
            for r in sets.records_of(name)
            if f"{name}/{r['key']}.jpg" not in twice
        ]
        for name in (LISTED, STRANGERS, *AGAIN)
    }


def verdict(found, truth):
    """What an answer says about one skull, in a form that a table can hold."""
    guess, share = found.species[0]
    listed = truth in SPECIES
    row = dict(truth=truth, guess=guess, hit=int(guess == truth), listed=int(listed))
    row |= dict(family=int(listed and family(guess) == family(truth)), second=found.species[1][0])
    return row | dict(share=round(share, 4), other=round(found.other, 4), named=int(found.listed))


def wilson(hits, n, z=1.96):
    middle = (hits + z * z / 2) / (n + z * z)
    half = z * math.sqrt(hits * (n - hits) / n + z * z / 4) / (n + z * z)
    return middle - half, middle + half


if __name__ == "__main__":
    rehearse = "--rehearse" in sys.argv
    if not rehearse and (not committed(FROZEN) or ONE.exists()):
        raise SystemExit("Freeze first, and confirm only once")
    frozen = json.loads(FROZEN.read_text())
    models = {k: arm(frozen[k], rehearse) for k in ARMS if k in frozen}
    if not rehearse:
        if len(models) < len(ARMS):
            raise SystemExit("An arm is missing from the freeze")
        models["E016 shipped"] = (*load(SHIPPED), locked(OLD, "bioclip2-224"))
    one, joint = [], []
    for name, rows in unseen(rehearse, frozen[ARMS[0]]).items():
        skulls = defaultdict(list)
        for i, r in enumerate(rows):
            skulls[r["skull"]].append(i)
        for who, (model, how, x) in models.items():
            for r in rows:
                row = dict(arm=who, set=name, at=r["at"].split("/")[-1], skull=r["skull"], view=r["view"], quality=r["quality"])
                row |= verdict(answer(model, how, x[r["at"]]), r["label"])
                one.append(row | dict(taught=int(r["label"] in set(model["names"].tolist()))))
            for at in skulls.values():
                for some in combinations(at, 2):
                    a, b = (rows[i] for i in some)
                    if a["view"] != b["view"]:
                        row = dict(arm=who, set=name, skull=a["skull"], views=f"{a['view']} + {b['view']}")
                        joint.append(row | verdict(answer(model, how, [x[a["at"]], x[b["at"]]]), a["label"]))
    if not rehearse:
        RESULTS.mkdir(parents=True, exist_ok=True)
        write(ONE, one)
        write(JOINT, joint)
    families = {k: family(k) for k in SPECIES}
    for name in dict.fromkeys(r["set"] for r in one):
        for who in models:
            mine = [r for r in one if r["arm"] == who and r["set"] == name]
            listed, away = [r for r in mine if r["listed"]], [r for r in mine if not r["listed"]]
            print(f"\n{name} · {who}")
            for v in SIDES if listed else ():
                some = [r["hit"] for r in listed if r["view"] == v]
                low, high = wilson(sum(some), len(some))
                print(f"  {v:6} {sum(some)}/{len(some)} photographs right, {low:.2f} to {high:.2f}")
            if listed:
                score = wide.tally(*([r[k] for r in listed] for k in ("truth", "view", "guess")), families)
                print("  ", {k: round(v, 3) for k, v in score.items()}, "turned away", sum(not r["named"] for r in listed))
                two = [r["hit"] for r in joint if r["arm"] == who and r["set"] == name and r["listed"]]
                print("   two sides together", sum(two), "of", len(two))
            if away:
                print("   strangers refused", sum(not r["named"] for r in away), "of", len(away))
