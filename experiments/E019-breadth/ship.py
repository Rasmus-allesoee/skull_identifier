"""Give the pair of E018 the world list. The encoders and directions stay as they are, only what the file knows about the answer grows.

ship.py pack [FOLDER ARM LIMITS LEAST MARGIN]   writes runs/models/world-pair.npz from the pair, the lengths of sizes.py and the limits of careful.py, and with the
                                   naming step of an arm of kaggle/refit.py instead of that of E018 when one is given
ship.py check      names the development finds with the shipped code and tables, to see that they do what the experiment did
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from careful import MIX

from skullid.identify import load
from skullid.species import SPECIES, world

OLD, NEW = Path("runs/models/north-33-pair.npz"), Path("runs/models/world-pair.npz")
FINAL = Path("runs/E018/colour-final/final/names.json")
LIMITS = (0.603, 0.911, 0.58)  # set by careful.py on the first half of the finders
FEW = 60

SECOND = 0.65  # overlap of two boxes below which both places are looked at, see boxes.py

def pack(folder=None, arm=None, limits=None, least=FEW, margin=None):
    today = {k: v[0] for k, v in world().items()}
    if folder:
        count = json.loads((Path(folder) / f"{arm}-grey-final-finds.json").read_text())
    else:
        rows = json.loads(FINAL.read_text())["rows"]
        count = Counter(r["label"] for r in rows if r["world"] == "finds")
    finds = Counter()
    for k, n in count.items():
        finds[today.get(k)] += n
    species = sorted(set(today.values()))
    lengths = {
        today[r["species"]]: r
        for r in reversed(list(csv.DictReader(open("results/E019/lengths.csv"))))
    }
    if set(species) - set(lengths):
        raise ValueError(f"No length for {set(species) - set(lengths)}")
    centres = {k: round(math.log(float(lengths[k]["typical_mm"])), 4) for k in species}
    own = {k: float(lengths[k]["spread"]) for k in species}
    more = dict(
        few=[k for k in species if finds[k] < int(least)],
        limits=json.loads(limits) if limits else LIMITS,
        lengths=dict(centres=centres, own=own, spread=0.12, mix=MIX),
    )
    with np.load(OLD, allow_pickle=False) as z:
        held = {k: z[k] for k in z}
    settings = json.loads(str(held.pop("settings"))) | dict(world=more, second_box=SECOND)
    for i, run in enumerate(("colour-final", "grey-final")) if folder else ():
        with np.load(Path(folder) / f"{arm}-{run}.npz", allow_pickle=False) as z:
            if {f"{i}.{k}" for k in z} != {k for k in held if k.startswith(f"{i}.")}:
                raise ValueError("The new layer has other parts than the old one")
            held |= {f"{i}.{k}": z[k] for k in z}
            # Without a place only the northern names answer, and every other name the layer knows speaks for another mammal.
            learned = {str(k) for k in z["names"]}
            settings["members"][i]["outside"] = sorted(learned - set(SPECIES))
    if folder:
        settings["few"] = [k for k in SPECIES if count.get(k, 0) < int(least)]
        settings["margin"] = float(margin)
    np.savez_compressed(NEW, settings=json.dumps(settings, sort_keys=True), **held)
    print(
        NEW,
        NEW.stat().st_size // 10**6,
        "MB,",
        len(species),
        "species,",
        len(species) - len(more["few"]),
        "with a say for colour",
    )
    load(NEW)


if __name__ == "__main__":
    dict(pack=pack)[sys.argv[1]](*sys.argv[2:])
