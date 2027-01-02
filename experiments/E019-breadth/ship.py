"""Give the pair of E018 the world list. The encoders and directions stay as they are, only what the file knows about the answer grows.

ship.py pack [FOLDER ARM LIMITS LEAST MARGIN]   writes runs/models/world-pair.npz from the pair, the lengths of sizes.py and the limits of careful.py, and with the
                                   naming step of an arm of kaggle/refit.py instead of that of E018 when one is given
ship.py join FOLDER BASE LATER RUN,RUN LIMITS LEAST MARGIN [FILE]   the form of January. Names with a find keep the layer BASE, and LATER adds all other names beside it. RUN is how
                                   the files of the first and the second look are called, and an encoder may follow after a colon
ship.py solo FOLDER ARM RUN ENCODER LIMITS THRESHOLD MARGIN [FILE]   one encoder with one layer that holds every name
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


def layer_of(folder, arm, run):
    """What kaggle/refit.py learned, under the name it has for a final run or for one that measures."""
    path = Path(folder) / f"{arm}-{run}-layer.npz"
    with np.load(path if path.exists() else Path(folder) / f"{arm}-{run}.npz", allow_pickle=False) as z:
        return {k: z[k] for k in z}


def finds_of(folder, arm, run, today):
    count = Counter()
    for k, n in json.loads((Path(folder) / f"{arm}-{run}-finds.json").read_text()).items():
        count[today.get(k)] += n
    return count


def join(folder, base, later, runs, limits, least=FEW, margin=0.0, to=NEW):
    today = {k: v[0] for k, v in world().items()}
    runs = [r.partition(":")[::2] for r in runs.split(",")]
    first, more = (finds_of(folder, arm, runs[-1][0], today) for arm in (base, later))
    finds = more | first
    with np.load(OLD, allow_pickle=False) as z:
        settings, held = json.loads(str(z["settings"])), {}
    heard, silent = set(), set()
    for i, (run, encoder) in enumerate(runs):
        one, other = layer_of(folder, base, run), layer_of(folder, later, run)
        learned = {str(k) for k in (*one["names"], *other["names"])}
        silent |= learned - set(today)  # fossils, and whatever names.py left out of world.csv
        heard |= {today[k] for k in learned & set(today)}
        held |= {f"{i}.{k}": v for k, v in one.items()} | {f"{i}.later_{k}": v for k, v in other.items()}
        settings["members"][i]["outside"] = sorted({str(k) for k in one["names"]} - set(SPECIES))
        if encoder:
            settings["members"][i] |= dict(encoder=encoder, encoder_sha=SPECS[encoder].sha)
    species = sorted(heard)
    more = dict(
        few=[k for k in species if finds[k] < int(least)],
        kept=[k for k in species if first[k]],
        limits=json.loads(limits),
        lengths=sized(species, today),
    )
    settings |= dict(world=more, second_box=SECOND, outlines=OUTLINES, few=[k for k in SPECIES if first[k] < int(least)], margin=float(margin))
    np.savez_compressed(to, settings=json.dumps(settings, sort_keys=True), **held)
    load(to)
    print(to, Path(to).stat().st_size // 10**6, "MB,", len(species), "species,", len(more["kept"]), "keep the first layer,", len(species) - len(more["few"]), "with a say for colour")
    print("learned but never named, since world.csv lacks them:", sorted(silent))


def solo(folder, arm, run, encoder, limits, threshold, margin, to=NEW):
    today = {k: v[0] for k, v in world().items()}
    layer, finds = layer_of(folder, arm, run), finds_of(folder, arm, run, today)
    with np.load(OLD, allow_pickle=False) as z:
        settings = json.loads(str(z["settings"]))
    first = settings.pop("members")[0]
    settings.pop("few", None)
    learned = {str(k) for k in layer["names"]}
    species = sorted({today[k] for k in learned & set(today)})
    settings |= first | dict(
        encoder=encoder,
        encoder_sha=SPECS[encoder].sha,
        outside=sorted(learned - set(SPECIES)),
        threshold=float(threshold),
        margin=float(margin),
        second_box=SECOND,
        outlines=OUTLINES,
        world=dict(few=[], kept=[], limits=json.loads(limits), lengths=sized(species, today)),
    )
    np.savez_compressed(to, settings=json.dumps(settings, sort_keys=True), **layer)
    load(to)
    print(to, Path(to).stat().st_size // 10**6, "MB,", len(species), "species,", sum(finds[k] > 0 for k in species), "of them with a find")
    print("learned but never named, since world.csv lacks them:", sorted(learned - set(today)))


if __name__ == "__main__":
    dict(solo=solo, pack=pack, lengths=lengths, eyes=eyes, outlines=outlines, join=join)[sys.argv[1]](*sys.argv[2:])
