"""Does the identifier name skulls as well when it cuts them out in a faster way? On the owner's Mac the outline takes longer than everything else together.

crop    cuts the development crops out as the tool does, with the outline model and size in the settings, and describes only the skulls alone, with both light encoders. The looks
        at the photograph itself do not change and lie in the outputs of light-grey and light-free-a, whose finds are taken in the same order until the time is up.
whole   looks for the skull in the whole photographs of boxes.py with a smaller outline. Where its box is another one than the box of 1,024 pixels, the new crop is cut out in full
        size and described in both ways, so that only the place of the skull differs.
"""

import csv
import io
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np

subprocess.run("pip install -q open_clip_torch onnx onnxruntime onnxscript timm kornia einops 2>&1 | tail -1", shell=True)
from PIL import Image, ImageOps  # noqa: E402

from skullbench.eight import seen, session  # noqa: E402
from skullbench.photos import fetch, index, read  # noqa: E402
from skullid.crop import around, overlap  # noqa: E402
from skullid.looks import Look, outline, usable  # noqa: E402
from skullid.outline import LONG, Outliner  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
late = lambda: time.time() - start > SETTINGS["seconds"]  # noqa: E731
of_run = lambda run, name: next(p for p in Path("/kaggle/input").rglob(name) if f"/skull-{run}/" in str(p))  # noqa: E731


def eyes():
    made = [(session(of_run(run, "tuned.pt"), f"/tmp/{run}.onnx"), grey) for run, grey in (("grey", True), ("free-a", False))]
    say("both encoders are ready")
    return made


def cut(cutter, crop):
    """The same steps as Identifier.cut."""
    small = crop.copy()
    small.thumbnail((1024, 1024))
    alpha = cutter(small)
    small.thumbnail((640, 640))
    return alpha.resize(small.size, Image.Resampling.BOX)


def crops():
    described = [[str(n) for n in np.load(of_run(f"light-{run}", "light.npz"))["names"]] for run in ("grey", "free-a")]
    where = index("/kaggle/input")
    names = [n for n in described[0] if n in set(described[1]) and n in where]
    names = names[SETTINGS.get("part", 0) :: SETTINGS.get("parts", 1)]
    say(len(names), "finds that both light encoders described", SETTINGS)
    pair, cutter = eyes(), Outliner(SETTINGS["cutter"], long=SETTINGS["long"], light=True)
    vectors, believed, spent, held = [], [], 0.0, []
    for n in names:
        with Image.open(io.BytesIO(read(where[n]))) as im:
            crop = im.convert("RGB")
        begun = time.time()
        alpha = cut(cutter, crop)
        spent += time.time() - begun
        believed.append(usable(outline(alpha)))
        vectors.append([seen(eye, Look(True, grey)(crop, alpha)) if believed[-1] else np.zeros(1024) for eye, grey in pair])
        held.append(np.packbits(np.asarray(alpha.resize((64, 64))) > 127))
        if len(vectors) in (5, 50) or len(vectors) % 200 == 0:
            say(len(vectors), "of", len(names), "believed", sum(believed), "seconds an outline", round(spent / len(vectors), 1))
        if late():
            say("out of time")
            break
    np.savez_compressed(work / "cuts.npz", names=np.array(names[: len(vectors)]), vectors=np.array(vectors, np.float16), believed=np.array(believed), outlines=np.array(held))
    say("done", len(vectors))


def whole():
    before = {r["id"]: r for r in csv.DictReader(open(of_run("boxes", "boxes-found.csv"))) if r["way"] == "cut"}
    rows = [r for r in csv.DictReader(open(next(p for p in Path("/kaggle/input").rglob("boxes.csv")))) if r["id"] in before]
    pair, small, full = eyes(), Outliner(SETTINGS["cutter"], long=SETTINGS["long"], light=True), Outliner(SETTINGS["cutter"], light=True)
    out, vectors = [], []
    opened = lambda r, data: ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")  # noqa: E731
    for r, im in fetch(rows, "large", opened, 4):
        if im is None:
            continue
        found = around(cut(small, im), im.size)
        old = json.loads(before[r["id"]]["box"])
        near = overlap(found, old) if found and old else float(found == old)
        row = dict(id=r["id"], box=json.dumps(found), near=round(near, 4), described="")
        if near < SETTINGS["same"]:
            crop = im.crop(found) if found else im
            alpha = cut(full, crop)
            alpha = alpha if usable(outline(alpha)) else None
            row["described"] = len(vectors)
            vectors.append([[seen(eye, Look(alone, grey)(crop, alpha)) for alone in (False, True)] for eye, grey in pair])
        out.append(row)
        if len(out) in (5, 50) or len(out) % 200 == 0:
            say(len(out), "of", len(rows), "with another box", len(vectors))
        if late():
            say("out of time")
            break
    with open(work / "whole.csv", "w") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    np.savez_compressed(work / "whole.npz", vectors=np.array(vectors, np.float16))
    say("done", len(out), "SAID with another box", len(vectors))


if __name__ == "__main__":
    say("sees", LONG, "pixels at full size")
    whole() if SETTINGS.get("whole") else crops()
