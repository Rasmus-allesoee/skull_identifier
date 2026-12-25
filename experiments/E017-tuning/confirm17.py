"""The single confirmation of E017. Every arm names each locked photograph once, then each skull as a whole.

confirm17.py [--rehearse]. Refuses to run without a committed frozen.json, or a second time. The arms are the E016 model as
shipped, the best untrained arm by the rules of the protocol, and the frozen setting. A rehearsal names development
finders instead, by models that never saw them, and writes into runs.
"""

import json
import sys
from pathlib import Path

import numpy as np
from final17 import FROZEN, outside, pairs, ready, run
from freeze17 import LISTED, STRANGERS
from places17 import shared

from skullbench import sets, wide
from skullbench.common import write
from skullbench.confirm import answers, committed, wilson
from skullbench.sides import SIDES
from skullid.identify import load
from skullid.species import SPECIES, family

RESULTS = Path("results/E017")
REHEARSAL = Path("runs/E017/rehearsal")
ONE, JOINT = "confirmation.csv", "confirmation-skulls.csv"
AGAIN = ("views-confirmation-v1", "views-strangers-v1")
ARMS = ("E017", "untrained")
OLD = Path("runs/E017/frozen-all")  # holds the locked photographs as the encoder of E016 sees them
SHIPPED = Path("runs/models/north-33.npz")


def locked(folder, stem):
    """{set/key: vector} of the locked photographs that a run described without knowing their names."""
    names = json.loads((Path(folder) / "later.json").read_text())
    return dict(zip(names, np.load(Path(folder) / f"{stem}-later.npy").astype(np.float32), strict=True))


def arm(setting, rehearse):
    """(model, settings, vectors by photograph). In a rehearsal the development finders stay out of the model."""
    folder, stem = setting["development" if rehearse else "folder"], setting["vectors"]
    table, x = run(folder, stem)
    model = ready(folder, stem, "held" if rehearse else "full")
    how = {k: setting[k] for k in ("sharpness", "agreement", "margin")} | dict(threshold=-9.0, refusal="similarity")
    vectors = {r["name"]: v for r, v in zip(table, x, strict=True)} if rehearse else locked(folder, stem)
    return model, how | dict(outside=outside(model)), vectors


def unseen(rehearse, folder):
    """{set: rows} with a name, a skull, a view and the truth. Skulls that somebody else also posted are left out."""
    twice = shared()
    if rehearse:
        table, _ = run(folder["development"], folder["vectors"])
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


if __name__ == "__main__":
    rehearse = "--rehearse" in sys.argv
    if not rehearse and (not committed(FROZEN) or (RESULTS / ONE).exists()):
        raise SystemExit("Freeze first, and confirm only once")
    frozen = json.loads(FROZEN.read_text())
    models = {k: arm(frozen[k], rehearse) for k in ARMS if k in frozen}
    if not rehearse:
        if len(models) < len(ARMS):
            raise SystemExit("An arm is missing from the freeze")
        models["E016 shipped"] = (*load(SHIPPED), locked(OLD, "bioclip2-224"))
    one, joint = answers(models, unseen(rehearse, frozen[ARMS[0]]))
    folder = REHEARSAL if rehearse else RESULTS
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / ONE, one)
    write(folder / JOINT, joint)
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
