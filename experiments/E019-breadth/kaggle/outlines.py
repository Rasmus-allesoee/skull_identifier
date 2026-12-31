"""Outline every photograph of the January training that has none, with the one model that the identifier uses, on graphics cards.

Crops of finds keep their ground, so only the outline is stored, in outline-100.csv under the names that the training looks for. Studio photographs of Blair are not cropped yet. A few of
every skull are, and lie with their outline in laid.csv like the skulls that lay.py made. The job stops in time and says what is missing.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

subprocess.run("pip install -q timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from skullbench import ground  # noqa: E402
from skullbench.photos import Shards, index, nearby, read  # noqa: E402
from skullid.outline import Outliner, quickest  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
where, cards = index(nearby("/kaggle/input", "/tmp/photos")), torch.cuda.device_count()
done = {r["name"] for n in ("outline-[0-9]*.csv", "cut-dynamic.csv") for p in find(n) for r in csv.DictReader(open(p)) if r["file"] in where}
roles = SETTINGS.get("roles", ["teach", "check", "clue"])
crops = [r for r in csv.DictReader(open(find("january.csv")[0])) if r["name"] in where and r["name"] not in done and r["role"] in roles]
count, studio = Counter(), []
blair = list(csv.DictReader(open(find("photos.csv")[0]))) if SETTINGS["each"] else []
for i in np.random.default_rng(31).permutation(len(blair)):
    r = blair[i]
    count[r["skull"], r["view"]] += 1
    if r["name"] in where and count[r["skull"], r["view"]] <= SETTINGS["each"]:
        studio.append(r)
jobs = [("crop", r) for r in crops] + [("studio", r) for r in studio]
jobs = jobs[:: SETTINGS.get("every", 1)]
say(len(crops), "crops without an outline,", len(studio), "studio photographs,", cards, "cards")


def close(im, alpha, margin=0.06):
    """The skull with a little ground around it."""
    box = alpha.point(lambda v: 255 * (v > 128)).getbbox() or (0, 0, *im.size)
    pad = int(margin * max(box[2] - box[0], box[3] - box[1]))
    box = max(box[0] - pad, 0), max(box[1] - pad, 0), min(box[2] + pad, im.width), min(box[3] + pad, im.height)
    return im.crop(box), alpha.crop(box)


def packed(im, kind):
    out = io.BytesIO()
    im.save(out, kind, quality=92)
    return out.getvalue()


def opened(job):
    im = Image.open(io.BytesIO(read(where[job[1]["name"]]))).convert("RGB")
    im.thumbnail((1024, 1024))
    return im


def one(model, job, im):
    """What is stored of one photograph, as (table, row, files)."""
    (kind, r), alpha = job, model(im)
    if kind == "studio":
        im, alpha = close(im, alpha)
    im.thumbnail((640, 640))
    alpha = alpha.resize(im.size, Image.Resampling.BOX)
    about = {k: round(v, 4) for k, v in ground.outline(alpha).items()}
    if kind == "crop":
        file = f"outline/{ground.stem(r['name'])}.png"
        return kind, dict(name=r["name"], file=file) | about, [(file, packed(alpha, "PNG"))]
    stem = f"studio/{Path(r['name']).stem}"
    row = dict(name=stem + ".jpg", kind="photos", label=r["label"], view=r["view"], world="museums", who=r["skull"], record=r["skull"], trust=1.0) | about
    return kind, row, [(stem + ".jpg", packed(im, "JPEG")), (stem + ".png", packed(alpha, "PNG"))]


models = [Outliner("BiRefNet_dynamic", f"cuda:{i}" if cards else quickest()) for i in range(max(cards, 1))]


def part(i):
    """The share of one card. Photographs are opened ahead, so that the card never waits."""
    if cards:
        torch.cuda.set_device(i)
    model, out, mine = models[i], [], jobs[i :: max(cards, 1)]
    with ThreadPoolExecutor(2) as pool:
        for a in range(0, len(mine), 16):
            if time.time() - start > SETTINGS["seconds"]:
                say("no time left for", len(mine) - a, "on card", i)
                break
            some = mine[a : a + 16]
            out += [one(model, j, im) for j, im in zip(some, pool.map(opened, some), strict=True)]
            if a % 1600 == 0:
                say(i, a, "of", len(mine))
    return out


with ThreadPoolExecutor(max(cards, 1)) as pool:
    made = [r for some in pool.map(part, range(max(cards, 1))) for r in some]
shards, tables = Shards(work / "outline-january"), dict(crop=[], studio=[])
for kind, row, files in made:
    tables[kind].append(row)
    for name, data in files:
        shards.add(name, data)
shards.close()
for kind, name in (("crop", "outline-100.csv"), ("studio", "laid.csv")):
    if tables[kind]:
        with open(work / name, "w") as f:
            out = csv.DictWriter(f, list(tables[kind][0]), lineterminator="\n")
            out.writeheader()
            out.writerows(tables[kind])
    say(kind, len(tables[kind]), "usable", sum(map(ground.usable, tables[kind])), "believed", sum(map(ground.believed, tables[kind])))
page = Image.new("RGB", (12 * 170, 16 * 170), "white")
pen = ImageDraw.Draw(page)
for n, i in enumerate(np.random.default_rng(6).permutation(len(made))[:192]):  # the skull alone, to be looked at
    kind, row, files = made[i]
    im = opened(("", row)) if kind == "crop" else Image.open(io.BytesIO(files[0][1]))
    alpha = Image.open(io.BytesIO(files[-1][1])).resize(im.size)
    im = Image.composite(im, Image.new("RGB", im.size, (110, 122, 108)), alpha)
    im.thumbnail((166, 166))
    page.paste(im, (n % 12 * 170, n // 12 * 170))
    pen.text((n % 12 * 170, n // 12 * 170), "" if ground.believed(row) else "not believed", fill="yellow")
page.save(work / "outlined.jpg", quality=88)
say("done")
