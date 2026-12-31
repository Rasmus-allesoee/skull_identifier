"""Lift museum skulls off their ground on graphics cards, so that lay.py can lay them on the grounds of finds as it does with the scans.

Reads skulls.csv, which names the crops that were judged to be a skull and the side each shows. Keeps every skull with a soft outline as WebP, shots.csv in
the form that shoot.py writes, and a sheet to look at. No label or ruler can come along, since only the outlined skull is kept.
"""

import csv
import io
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SETTINGS = json.loads(os.environ["JOB"])
if "CARD" not in os.environ:
    subprocess.run("pip install -q timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from skullbench import ground  # noqa: E402
from skullbench.photos import Shards, index, nearby, read  # noqa: E402
from skullid.outline import Outliner, quickest  # noqa: E402

start = time.time()
cards = torch.cuda.device_count()
if cards and "CARD" not in os.environ:  # one process for every card
    nearby("/kaggle/input", "/tmp/photos")
    runs = []
    for i in range(cards):
        mine = dict(CARD=str(i), CARDS=str(cards), CUDA_VISIBLE_DEVICES=str(i))
        runs.append(subprocess.Popen([sys.executable, os.path.abspath(sys.argv[0])], env=os.environ | mine))
        time.sleep(15)  # each one unpacks the code first
    sys.exit(max(r.wait() for r in runs))
card, many = int(os.environ.get("CARD", 0)), int(os.environ.get("CARDS", 1))
work = Path("/kaggle/working") / f"card{card}"
work.mkdir(parents=True)
say = lambda *a: print(f"[{card}]", round(time.time() - start), "s", *a, flush=True)  # noqa: E731
where = index(nearby("/kaggle/input", "/tmp/photos"))
table = next(Path("/kaggle/input").rglob("skulls.csv"))
rows = [r for r in csv.DictReader(open(table)) if r["name"] in where][card::many][: SETTINGS.get("first")]
model = Outliner("BiRefNet_dynamic", "cuda" if cards else quickest())
say(len(rows), "skulls, model ready")


def opened(r):
    im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
    im.thumbnail((1024, 1024))
    return im


shards, shots, tiles = Shards(work / "lifted"), [], []
shown = set(np.random.default_rng(card).permutation(len(rows))[: 96 // many].tolist())
with ThreadPoolExecutor(2) as early:
    for n, (r, im) in enumerate(zip(rows, early.map(opened, rows), strict=True)):
        alpha = model(im)
        out = im.copy()
        out.putalpha(alpha)
        out.thumbnail((640, 640), Image.Resampling.LANCZOS)
        box = out.getchannel("A").point(lambda v: 255 * (v > 8)).getbbox()
        if not box:
            say("nothing found on", r["name"])
            continue
        out, held = out.crop(box), io.BytesIO()
        out.save(held, "WEBP", quality=92)
        name = f"{SETTINGS['kind']}/{Path(r['name']).stem}.webp"
        shards.add(name, held.getvalue())
        found = {k: round(v, 4) for k, v in ground.outline(alpha).items()}
        shots.append(
            dict(
                name=name,
                kind=SETTINGS["kind"],
                label=r["label"],
                who=r["record"],
                uid=r["record"],
                view=r["side"],
                trust=SETTINGS["trust"],
                towards="",
                up="",
                **found,
            )
        )
        if n in shown:
            tiles.append((out.copy(), r["label"]))
        if n % 200 == 0:
            say(n, "of", len(rows))
shards.close()
with open(work / "shots.csv", "w") as f:
    w = csv.DictWriter(f, list(shots[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(shots)
page = Image.new("RGB", (12 * 170, (len(tiles) + 11) // 12 * 190), (90, 140, 90))
pen = ImageDraw.Draw(page)
for n, (im, words) in enumerate(tiles):
    im.thumbnail((166, 166))
    page.paste(im, (n % 12 * 170, n // 12 * 190 + 18), im)
    pen.text((n % 12 * 170, n // 12 * 190 + 2), words[:27], fill="white")
page.save(work / f"lifted{card}.jpg", quality=88)
say(
    "SAID",
    len(shots),
    "skulls lifted,",
    len({r["label"] for r in shots}),
    "species, in one piece",
    round(float(np.mean([r["biggest"] > 0.97 for r in shots])), 3),
)
