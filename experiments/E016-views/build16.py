"""Fit the frozen setting on every reference and write the model file the command reads.

build16.py [PATH]. Settings come from frozen.json. The file stays local with the other weights.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from choose16 import DOGS, NAMES
from mix16 import photos

from skullbench import sides
from skullbench.common import digest, rows
from skullid.evidence import OTHER, fit_lengths
from skullid.identify import save
from skullid.species import SPECIES, TYPICAL

HERE = Path(__file__).resolve().parent
CHOSEN = HERE / "frozen.json"
MODEL = Path("runs/models/north-33.npz")
REGIONAL = 0.09  # shift of species means between museums, estimated in E013


def lengths(data, without=None):
    """Measured skulls, rough adult values for the rest, and any length for another mammal."""
    known = {r["key"]: float(r["length_mm"]) for r in rows("results/E014/lengths.csv")}
    held = [r for r in data.rows if r["key"] in known and sides.skull(r) != without]
    model = fit_lengths([known[r["key"]] for r in held], [r["label"] for r in held])
    own = {k: TYPICAL[k][1] for k in data.names if k not in model["centres"]}
    model["centres"] |= {k: math.log(TYPICAL[k][0]) for k in own} | {OTHER: math.log(120)}
    if set(model["centres"]) != {*data.names, OTHER}:
        raise ValueError("A species has no length")
    return model | dict(regional=REGIONAL, own=own | {OTHER: 1.0})


def fitted(data, setting):
    """All references in place, nobody left out."""
    extra = np.full(len(data.strangers), setting["teach"])
    ready = sides.prepare(data, np.ones(len(data.rows), bool), "side", setting["shrinkage"], extra)
    return sides.export(sides.adopted(ready, setting, DOGS, setting["blend"]))


def settings(data, frozen):
    keep = {k: frozen[k] for k in ("close", "sharpness", "agreement", "threshold", "refusal", "margin")}
    if frozen["teach"]:
        keep["outside"] = sorted({r["label"] for r in data.strangers})
    return keep | dict(lengths=lengths(data))


if __name__ == "__main__":
    frozen, data = json.loads(CHOSEN.read_text()), photos(names=NAMES)
    if set(NAMES) != set(SPECIES):
        raise ValueError("The list of names differs from the shipped one")
    path = Path(sys.argv[1]) if sys.argv[1:] else MODEL
    save(path, fitted(data, frozen), **settings(data, frozen))
    print(len(data.rows), "photographs", len(set(data.skulls)), "skulls", len(data.strangers), "outside", path)
    print(digest(path.read_bytes()), path.stat().st_size)
