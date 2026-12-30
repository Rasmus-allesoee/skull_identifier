"""Cut the skulls out of photographs from museum drawers, on processors.

black   studio photographs of the Smithsonian on black cloth. One skull a picture, so the biggest bone-coloured thing is taken and the scale painted out.
search  tables with labels, rulers, jaws and skins. BiRefNet lite marks everything that stands out, cards.things adds what is too small for it, and each
        thing becomes a picture of its own. The sorting model then says which of them is a skull and from which side, see sort.py.
Keeps thumbs-N.tar with the crops, crops.csv and sheets for the eye.
"""

import csv
import io
import json
import os
import random
import subprocess
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

SETTINGS = json.loads(os.environ["JOB"])
if SETTINGS["mode"] == "search":
    subprocess.run("pip install -q timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from skullbench import cards  # noqa: E402
from skullbench.photos import Shards, index, read  # noqa: E402

start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
find = lambda name: next(Path("/kaggle/input").rglob(name))  # noqa: E731
LONG, SMALLEST, MOST = 1024, 90, 6
model = None


def held(im):
    out = io.BytesIO()
    im.thumbnail((LONG, LONG), Image.Resampling.LANCZOS)
    im.save(out, "JPEG", quality=92)
    return out.getvalue()


def within(a, b):
    """Share of box a that lies in box b."""
    across, down = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(across, 0) * max(down, 0) / max((a[2] - a[0]) * (a[3] - a[1]), 1)


def black(im):
    got = cards.on_black(im)
    return [(got[0], got[1], "black")] if got else [(im, [0, 0, *im.size], "whole")]


def search(im):
    """Every thing that could be a skull, as (crop, box, who found it)."""
    global model
    from scipy import ndimage as nd

    from skullid.crop import overlap

    if model is None:
        import torch

        from skullid.outline import Outliner

        torch.set_num_threads(SETTINGS.get("threads", 2))
        model = Outliner("BiRefNet_lite")
    small = im.copy()
    small.thumbnail((LONG, LONG))
    solid = nd.binary_closing(np.asarray(model(small)) > 128, np.ones((5, 5)))
    marks, _ = nd.label(solid)
    boxes, scale = [], im.width / small.width
    for ys, xs in nd.find_objects(marks):
        boxes.append(([v * scale for v in (xs.start, ys.start, xs.stop, ys.stop)], "outline"))
    found, _, shrunk, _ = cards.things(im)
    boxes += [([v / shrunk for v in r["box"]], "ground") for r in found if not cards.card(r)]
    kept = []
    for (x0, y0, x1, y1), who in sorted(boxes, key=lambda b: -(b[0][2] - b[0][0]) * (b[0][3] - b[0][1])):
        side = max(x1 - x0, y1 - y0)
        pad = 0.06 * side
        box = [int(max(x0 - pad, 0)), int(max(y0 - pad, 0)), int(min(x1 + pad, im.width)), int(min(y1 + pad, im.height))]
        if side < SMALLEST or any(overlap(box, b) > 0.75 for _, b, _ in kept):
            continue
        if who == "ground" and any(other == "outline" and within(box, b) > 0.5 for _, b, other in kept):
            continue  # a piece of something that is already whole
        kept.append((im.crop(box), box, who))
    return kept[:MOST]


def one(job):
    r, place = job
    im = Image.open(io.BytesIO(read(place))).convert("RGB")
    out = []
    for k, (crop, box, who) in enumerate((black if SETTINGS["mode"] == "black" else search)(im)):
        size = crop.size
        out.append((dict(name=f"thumbs/{r['id']}-{k}.jpg", id=r["id"], label=r["label"], record=r["record"], view=r.get("view", ""), source=r["source"],
                         width=size[0], height=size[1], box=" ".join(map(str, box)), who=who), held(crop)))  # fmt: skip
    return out


def sheet(rows, pictures, to):
    page = Image.new("RGB", (12 * 170, (len(rows) + 11) // 12 * 190), "white")
    pen = ImageDraw.Draw(page)
    for n, r in enumerate(rows):
        im = Image.open(io.BytesIO(pictures[r["name"]]))
        im.thumbnail((166, 166))
        page.paste(im, (n % 12 * 170, n // 12 * 190 + 18))
        pen.text((n % 12 * 170, n // 12 * 190 + 2), f"{r['label'][:19]} {r['view'][:7]}", fill="red")
    page.save(to, quality=88)


if __name__ == "__main__":
    where = index("/kaggle/input")
    rows = [r for r in csv.DictReader(open(find(SETTINGS["table"]))) if f"web/{r['id']}.jpg" in where]
    if SETTINGS.get("presort"):
        chance = {r["name"]: float(r["chance"]) for p in Path("/kaggle/input").rglob("presort-*.csv") for r in csv.DictReader(open(p))}
        always = tuple(SETTINGS.get("always", []))
        rows = [r for r in rows if r["source"].startswith(always) or chance.get(f"web/{r['id']}.jpg", 0) >= SETTINGS["presort"]]
    if done := SETTINGS.get("done"):  # how far each part of an earlier round came, so that the next one takes the rest
        rows = [r for i, r in enumerate(rows) if i // len(done) >= done[i % len(done)]]
    rows = rows[SETTINGS.get("part", 0) :: SETTINGS.get("parts", 1)]
    say(len(rows), "pictures of", len({r["label"] for r in rows}), "species")
    shards, table, sample = Shards(work / "thumbs"), [], {}
    chosen = {r["id"] for r in random.Random(29).sample(rows, min(96, len(rows)))}
    whole = {}
    with ProcessPoolExecutor(SETTINGS.get("at_once", 4)) as pool:
        for n, out in enumerate(pool.map(one, [(r, where[f"web/{r['id']}.jpg"]) for r in rows], chunksize=4), 1):
            for r, data in out:
                shards.add(r["name"], data)
                table.append(r)
                if r["id"] in chosen:
                    sample[r["name"]] = data
                if r["who"] == "whole" and len(whole) < 96:
                    whole[r["name"]] = data
            if n in (20, 100) or n % 500 == 0:
                say(n, "of", len(rows), len(table), "crops")
            if time.time() - start > SETTINGS.get("seconds", 30000):
                say("out of time at", n)
                break
    shards.close()
    with open(work / "crops.csv", "w") as f:
        w = csv.DictWriter(f, list(table[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(table)
    sheet([r for r in table if r["name"] in sample][:192], sample, work / "sample.jpg")
    if whole:
        sheet([r for r in table if r["name"] in whole], whole, work / "whole.jpg")
    say("SAID", len(table), "crops of", len({r["id"] for r in table}), "pictures,", sum(r["who"] == "whole" for r in table), "not cut")
    say("done")
