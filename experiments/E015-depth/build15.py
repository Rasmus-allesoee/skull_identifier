"""Fit a setting on every reference and write the model file the command reads.

build15.py. Settings come from frozen.json. The file stays local with the other weights.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
from mix15 import SHARP, everything

from skullbench.common import digest, rows
from skullbench.north import THIRTY as SPECIES
from skullid import layer, whiten, worlds
from skullid.evidence import OTHER, fit_lengths
from skullid.identify import save
from skullid.species import TYPICAL

HERE = Path(__file__).resolve().parent
CHOSEN = HERE / "frozen.json"
REGIONAL = 0.09  # shift of species means between museums, estimated in E013

MODEL = Path("runs/models/north-30.npz")  # the thirty names of E014 and E015


def fitted(data, setting):
    """All references in place, nobody left out."""
    x, labels, place = data.x, data.labels, data.worlds
    if setting["teach"]:
        x = np.concatenate([x, data.stranger_x])
        labels = np.concatenate([labels, [r["label"] for r in data.strangers]])
        place = np.concatenate([place, np.full(len(data.strangers), "finds")])
    args = (x, labels, place, data.rendered, data.views, setting["shrinkage"], setting["mode"])
    found = worlds.fit(*args)
    if setting["layer"]:
        style = found["centre"], found["matrix"]
        z = whiten.apply(style, x)
        flat = whiten.apply(style, data.views.reshape(-1, data.views.shape[-1]))
        z[data.rendered] = flat.reshape(data.views.shape).mean(1)
        target = np.searchsorted(found["names"], labels)
        start = SHARP * found["directions"]
        weight = layer.balanced(labels, place)
        w, b = layer.train(z, target, weight, start, setting["layer"])
        found |= dict(directions=w / SHARP, offsets=b / SHARP)
    return found


def lengths(data, without=None):
    """Measured skulls, rough adult values for the rest, and any length for another mammal."""
    known = {r["key"]: float(r["length_mm"]) for r in rows("results/E014/lengths.csv")}
    held = [r for r in data.rows if r["key"] in known and r["key"] != without]
    model = fit_lengths([known[r["key"]] for r in held], [r["label"] for r in held])
    own = {k: TYPICAL[k][1] for k in SPECIES if k not in model["centres"]}
    model["centres"] |= {k: math.log(TYPICAL[k][0]) for k in own} | {OTHER: math.log(120)}
    if set(model["centres"]) != {*SPECIES, OTHER}:
        raise ValueError("A species has no length")
    return model | dict(regional=REGIONAL, own=own | {OTHER: 1.0})


def settings(data, frozen):
    keep = {k: frozen[k] for k in ("close", "sharpness", "threshold", "refusal", "margin")}
    if frozen["teach"]:
        keep["outside"] = sorted({r["label"] for r in data.strangers})
    return keep | dict(lengths=lengths(data))


if __name__ == "__main__":
    frozen, data = json.loads(CHOSEN.read_text()), everything()
    path = Path(sys.argv[1]) if sys.argv[1:] else MODEL
    save(path, fitted(data, frozen), **settings(data, frozen))
    print(len(data.rows), "references", len(data.strangers), "outside", path)
    print(digest(path.read_bytes()), path.stat().st_size)
