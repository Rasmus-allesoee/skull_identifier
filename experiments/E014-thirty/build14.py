"""Fit the frozen recipe on every reference and write the model file the command reads.

build14.py. Settings come from frozen.json. The file stays local with the other weights.
"""

from pathlib import Path

import numpy as np
from gain14 import lengths
from mix14 import RESULTS, Data, chosen

from skullbench.common import digest, rows
from skullid.identify import save

MODEL = Path("runs/models/north-30.npz")  # the thirty names of E014 and E015


def fitted(data, setting):
    """All references in place, nobody left out."""
    how = {k: v for k, v in setting.items() if k != "close"}
    return data.fit(np.ones(len(data.rows), dtype=bool), **how)


def sizes(data):
    """Skull lengths of the measured references, and rough adult values for the rest."""
    known = {r["key"]: float(r["length_mm"]) for r in rows(RESULTS / "lengths.csv")}
    held = [i for i, r in enumerate(data.rows) if r["key"] in known]
    return lengths([known[data.rows[i]["key"]] for i in held], list(data.labels[held]))


if __name__ == "__main__":
    setting, frozen = chosen()
    data = Data(close=setting["close"])
    keep = ("close", "sharpness", "threshold", "refusal", "references")
    extra = {k: frozen[k] for k in keep}
    if frozen["length"] == "optional":
        extra["lengths"] = sizes(data)
    save(MODEL, fitted(data, setting), **extra)
    print(len(data.rows), "references", MODEL, digest(MODEL.read_bytes()), MODEL.stat().st_size)
