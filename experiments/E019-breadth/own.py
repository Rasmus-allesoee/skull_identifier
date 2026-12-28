"""The owner's skulls with the world list, told only that they come from Denmark, with and without the measured length. A private test, never a reference.

own.py see      describes the cut-outs with one model after the other and keeps each result in runs. Needs .local/torch, about 2 GB and half an hour
own.py score    names them. Only species and answers are written to results
"""

import csv
import json
import resource
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from skullbench import own
from skullid.encoders import Encoder
from skullid.identify import MODEL, answer, load, looked, weights_of
from skullid.looks import outline, usable
from skullid.outline import Outliner
from skullid.place import Places
from skullid.species import world

KEPT, OUT = Path("runs/E019/own"), Path("results/E019/own.csv")


def told(done, of, start, what):
    """How far it is and when it will be finished."""
    left = (time.time() - start) / max(done, 1) * (of - done)
    ready = time.strftime("%H:%M", time.localtime(time.time() + left))
    most = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1e9 if sys.platform == "darwin" else 1e6
    )
    print(
        f"{time.strftime('%H:%M')} {what}: {done} of {of}, this step is done about {ready}, most memory {most:.1f} GB",
        flush=True,
    )


def step(which):
    """One model on every cut-out, kept after each one, so that it can stop and go on at any time. outline, or the number of an encoder."""
    KEPT.mkdir(parents=True, exist_ok=True)
    settings = load(MODEL)[1]
    paths = sorted(own.PHOTOS.glob("*.png"))
    todo = [
        p
        for p in paths
        if not (KEPT / f"{p.stem}.{which}{'.png' if which == 'outline' else '.npy'}").exists()
    ]
    if not todo:
        return
    if which == "outline":
        import torch

        torch.set_num_threads(2)
        cutter = Outliner(settings["members"][0]["cutter"])
    else:
        how = settings["members"][int(which)]
        encode = Encoder(how["encoder"], weights_of(how), 2)
    start = time.time()
    for n, path in enumerate(todo, 1):
        with Image.open(path) as im:
            crop = im.convert("RGB")
        if which == "outline":  # the same steps as Identifier.outline
            small = crop.copy()
            small.thumbnail((1024, 1024))
            alpha = cutter(small)
            small.thumbnail((640, 640))
            alpha.resize(small.size, Image.Resampling.BOX).save(
                KEPT / f"{path.stem}.outline.png"
            )
        else:
            with Image.open(KEPT / f"{path.stem}.outline.png") as im:
                alpha = im.convert("L")
            alpha = alpha if usable(outline(alpha)) else None
            np.save(KEPT / f"{path.stem}.{which}.npy", looked(encode, how, crop, alpha))
        if n in (1, 2) or n % 5 == 0 or n == len(todo):
            told(
                n,
                len(todo),
                start,
                dict(outline="cutting out", **{"0": "colour model", "1": "grey model"})[which],
            )


def see():
    """Every model in a process of its own, so that its memory is given back."""
    for which in ("outline", "0", "1"):
        subprocess.run([sys.executable, __file__, "step", which], check=True)


def score():
    (fitted, settings), spot, rows = load(MODEL), Places().find("Denmark"), []
    seen = {}
    for path in sorted(KEPT.glob("*.0.npy")):
        skull, _, side = path.name.removesuffix(".0.npy").rpartition("-")
        seen.setdefault(skull, {})[side] = np.stack(
            [np.load(path), np.load(str(path).replace(".0.npy", ".1.npy"))]
        )
    for r in json.loads(own.RECORDS.read_text()):
        truth = world()[r["label"]][0] if r["label"] in world() else r["label"]
        for views in own.VIEWS:
            if not all(v in seen[r["key"]] for v in views):
                continue
            x = [seen[r["key"]][v] for v in views]
            for place in ("none", "Denmark"):
                for mm in (None, r["length_mm"]):
                    found = answer(
                        fitted, settings, x, mm, spot=spot if place != "none" else None
                    )
                    guess = found.species[0][0]
                    rank, said, _ = found.sure_of or ("", "", 0)
                    rows.append(
                        dict(
                            skull=r["key"],
                            truth=truth,
                            on_the_list=int(r["label"] in world()),
                            views=" + ".join(views),
                            place=place,
                            length="yes" if mm else "none",
                            guess=guess,
                            hit=int(guess == truth),
                            says=rank,
                            said=said or "",
                        )
                    )
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    for one in (True, False):
        for place in ("none", "Denmark"):
            for length in ("none", "yes"):
                some = [
                    r
                    for r in rows
                    if (" + " not in r["views"]) == one
                    and r["place"] == place
                    and r["length"] == length
                ]
                missed = sorted({(r["truth"], r["guess"]) for r in some if not r["hit"]})
                print(
                    "one photograph" if one else "several",
                    place,
                    "length",
                    length,
                    sum(r["hit"] for r in some),
                    "of",
                    len(some),
                    missed,
                )


if __name__ == "__main__":
    dict(see=see, step=step, score=score)[sys.argv[1]](*sys.argv[2:])
