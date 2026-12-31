"""Give the pair of E018 the world list. The encoders and directions stay as they are, only what the file knows about the answer grows.

ship.py pack [FOLDER ARM LIMITS LEAST MARGIN]   writes runs/models/world-pair.npz from the pair, the lengths of sizes.py and the limits of careful.py, and with the
                                   naming step of an arm of kaggle/refit.py instead of that of E018 when one is given
ship.py lengths    puts the lengths of sizes.py into the shipped file and changes nothing else
ship.py eyes light|full   ties the shipped file to the encoders with weights of eight bits, or back to those in half precision. Nothing else changes, see eight.py
ship.py outlines   lets a computer without a graphics chip draw its outlines at the size that cuts.py allowed. Nothing else changes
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

from skullid.encoders import SPECS
from skullid.identify import load
from skullid.species import SPECIES, world

OLD, NEW = Path("runs/models/north-33-pair.npz"), Path("runs/models/world-pair.npz")
FINAL = Path("runs/E018/colour-final/final/names.json")
LIMITS = (0.603, 0.911, 0.58)  # set by careful.py on the first half of the finders
FEW = 60

SECOND = 0.65  # overlap of two boxes below which both places are looked at, see boxes.py
OUTLINES = {k: ["BiRefNet_dynamic", 512] for k in ("whole", "skull")}  # on a computer without a graphics chip, see cuts.py

def sized(species, today):
    """Typical length of every species and how much it varies, as the file holds them."""
    known = {today[r["species"]]: r for r in reversed(list(csv.DictReader(open("results/E019/lengths.csv")))) if r["species"] in today}
    if set(species) - set(known):
        raise ValueError(f"No length for {set(species) - set(known)}")
    centres = {k: round(math.log(float(known[k]["typical_mm"])), 4) for k in species}
    return dict(centres=centres, own={k: float(known[k]["spread"]) for k in species}, spread=0.12, mix=MIX)


def lengths():
    today = {k: v[0] for k, v in world().items()}
    with np.load(NEW, allow_pickle=False) as z:
        held = {k: z[k] for k in z}
    settings = json.loads(str(held.pop("settings")))
    before = settings["world"]["lengths"]["centres"]
    settings["world"]["lengths"] = sized(sorted(before), today)
    after = settings["world"]["lengths"]["centres"]
    np.savez_compressed(NEW, settings=json.dumps(settings, sort_keys=True), **held)
    load(NEW)
    print(len(after), "species,", sum(abs(after[k] - before[k]) > 0.1 for k in after), "lengths moved by more than a tenth")


def eyes(which):
    with np.load(NEW, allow_pickle=False) as z:
        held = {k: z[k] for k in z}
    settings = json.loads(str(held.pop("settings")))
    for how in settings["members"]:
        name = how["encoder"].removesuffix("-light") + ("-light" if which == "light" else "")
        how |= dict(encoder=name, encoder_sha=SPECS[name].sha)
    np.savez_compressed(NEW, settings=json.dumps(settings, sort_keys=True), **held)
    print([how["encoder"] for how in load(NEW)[1]["members"]])


def outlines():
    with np.load(NEW, allow_pickle=False) as z:
        held = {k: z[k] for k in z}
    settings = json.loads(str(held.pop("settings")))
    settings["outlines"] = OUTLINES
    np.savez_compressed(NEW, settings=json.dumps(settings, sort_keys=True), **held)
    print(load(NEW)[1]["outlines"])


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
    more = dict(
        few=[k for k in species if finds[k] < int(least)],
        limits=json.loads(limits) if limits else LIMITS,
        lengths=sized(species, today),
    )
    with np.load(OLD, allow_pickle=False) as z:
        held = {k: z[k] for k in z}
    settings = json.loads(str(held.pop("settings"))) | dict(world=more, second_box=SECOND, outlines=OUTLINES)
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
    dict(pack=pack, lengths=lengths, eyes=eyes, outlines=outlines)[sys.argv[1]](*sys.argv[2:])
