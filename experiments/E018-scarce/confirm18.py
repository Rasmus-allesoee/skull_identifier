"""The single confirmation of E018. E017 as shipped and the frozen model name every locked photograph once.

confirm18.py [--rehearse]. Refuses to run without a committed frozen.json, or a second time. A rehearsal names half of the development finds with the
model that never saw them, for both arms, and writes into runs. It shows that the script works and nothing else.
"""

import json
import sys
from pathlib import Path

import numpy as np
from freeze18 import FROZEN, model_of, skulls, vectors
from freeze18 import outside as outside_of

from skullbench import sets
from skullbench.common import digest, write
from skullbench.confirm import answers, committed
from skullid.identify import load

RESULTS, REHEARSAL = Path("results/E018"), Path("runs/E018/rehearsal")
ONE, JOINT = "confirmation.csv", "confirmation-skulls.csv"
FINDS, COLLECTIONS, STRANGERS = "scarce-finds-v1", "scarce-collections-v1", "scarce-strangers-v1"
SHIPPED, DESCRIBED = Path("runs/models/north-33-tuned.npz"), Path("runs/E018/describe")


def blind(record):
    """The name under which a locked photograph was described, which says nothing about it."""
    return f"fresh/{digest(record['id'])[:16]}.jpg"


def unseen():
    return {s: [dict(r, at=blind(r), skull=r["key"][:-1]) for r in sets.records_of(s)] for s in (FINDS, COLLECTIONS, STRANGERS)}


def arm(frozen, rehearse):
    """(model, settings, vectors by photograph) of the frozen setting."""
    folder, way = frozen["development" if rehearse else "folder"], frozen["way"]
    held, model = json.loads((Path(folder) / "names.json").read_text()), model_of(folder, way)
    how = {k: frozen[k] for k in ("sharpness", "agreement", "margin")}
    how |= dict(threshold=-9.0, refusal="similarity", outside=outside_of(model))
    names, x = (held["names"], vectors(folder, way)) if rehearse else (held["later"], vectors(folder, way, "later"))
    return model, how, dict(zip(names, x, strict=True))


def practice(folder):
    """Half of the development photographs, as if they were locked."""
    held, skull = json.loads((Path(folder) / "names.json").read_text()), skulls()
    some = [dict(r, at=n, skull=skull.get(n, n), quality="") for n, r in zip(held["names"], held["rows"], strict=True) if r["role"] == "check"]
    return dict(development=[r for r in some if int(digest(r["skull"])[:8], 16) % 2])


if __name__ == "__main__":
    rehearse = "--rehearse" in sys.argv
    if not rehearse and (not committed(FROZEN) or (RESULTS / ONE).exists()):
        raise SystemExit("Freeze first, and confirm only once")
    frozen = json.loads(FROZEN.read_text())["E018"]
    models = dict(E018=arm(frozen, rehearse))
    if rehearse:
        models["E017 shipped"] = arm(frozen | dict(way="photo"), True)
    else:
        names = json.loads((DESCRIBED / "names.json").read_text())
        models["E017 shipped"] = (*load(SHIPPED), dict(zip(names, np.load(DESCRIBED / "tune-final.npy").astype(np.float32), strict=True)))
    held = practice(frozen["development"]) if rehearse else unseen()
    missing = {who: sum(r["at"] not in x for some in held.values() for r in some) for who, (_, _, x) in models.items()}
    if any(missing.values()):
        raise SystemExit(f"Not every photograph was described: {missing}")
    one, joint = answers(models, held)
    folder = REHEARSAL if rehearse else RESULTS
    folder.mkdir(parents=True, exist_ok=True)
    write(folder / ONE, one)
    write(folder / JOINT, joint)
    print(len(one), "answers and", len(joint), "pairs in", folder, "- read them with tell18.py")
