"""Lay the photographs of 3D skulls, or museum skulls without their ground, on the empty grounds of finds, with the light and colour of what lay there. Processors are enough.

Reads what shoot.py or lift.py stored. The outline is known exactly, so nothing has to be cut out. Keeps the pictures with their outlines in archives, laid.csv and a sheet to look at.
"""

import csv
import io
import json
import os
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageOps

from skullbench import ground
from skullbench.photos import Shards, index, nearby, read

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
FIELDS = ["name", "kind", "label", "view", "world", "who", "record", "trust", "area", "unsure", "biggest", "towards", "up", "uid"]  # fmt: skip
shots = [r for p in Path("/kaggle/input").rglob("shots.csv") for r in csv.DictReader(open(p))]
shots = list({r["name"]: r for r in shots}.values())  # a skull listed twice was photographed twice
where = index(nearby("/kaggle/input", "/tmp/photos"))
table = next(Path("/kaggle/input").rglob("grounds.csv"))
grounds = [r for r in csv.DictReader(open(table)) if r["file"] in where]
shots = [r for r in shots if r["name"] in where]
never = set(SETTINGS.get("never", []))  # models that failed the look, see results/E019/scans-look.csv
say("left out after the look:", sorted({(r["label"], r["uid"]) for r in shots if r["uid"] in never}))
shots = [r for r in shots if r["uid"] not in never]
say(
    len(shots),
    "pictures of",
    len({r["uid"] for r in shots}),
    "skulls,",
    len(grounds),
    "grounds",
)


def made(job):
    r, seed = job
    rng = np.random.default_rng([29, seed])
    im, share = ground.lone(Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGBA"))
    im = ImageOps.expand(im, int(rng.uniform(0.02, 0.12) * max(im.size)), (0, 0, 0, 0))
    skull, alpha = im.convert("RGB"), im.getchannel("A")
    g = grounds[rng.integers(len(grounds))]
    under = Image.open(io.BytesIO(read(where[g["file"]]))).convert("RGB")
    wanted = [float(g[k]) for k in ("red", "green", "blue", "spread")]
    skull = ground.bony(skull, alpha)
    skull = ground.dyed(skull, ground.tint(skull, alpha), wanted, rng.uniform(0.3, 1.0))
    out = ground.laid(skull, alpha, ground.piece(under, skull.size, rng), rng)
    picture, outline = io.BytesIO(), io.BytesIO()
    out.convert("RGB").save(picture, "JPEG", quality=92)
    alpha.save(outline, "PNG")
    stem = "laid/" + Path(r["name"]).stem
    row = dict(
        name=stem + ".jpg", kind=r.get("kind") or "scans", label=r["label"], view=r.get("view", ""), world="museums", who=r["who"], record=r["who"],
        trust=r.get("trust") or SETTINGS["trust"],
        towards=r["towards"], up=r["up"], uid=r["uid"], **{k: round(v, 4) for k, v in ground.outline(alpha).items()},
    )  # fmt: skip
    return row, picture.getvalue(), outline.getvalue(), share


rows, shards, shares = [], Shards(work / "laid"), {}
with ProcessPoolExecutor(os.cpu_count()) as pool:
    for row, picture, outline, share in pool.map(
        made, [(r, i) for i, r in enumerate(shots)], chunksize=16
    ):
        shards.add(row["name"], picture)
        shards.add(row["name"].replace(".jpg", ".png"), outline)
        rows.append(row)
        shares.setdefault(row["uid"], []).append(share)
        if len(rows) % 1000 == 0:
            say(len(rows), "laid")
shards.close()
# A jaw apart is cut away, but a model that is one heap of pieces teaches nothing.
pieces = {k for k, v in shares.items() if np.mean(v) < 0.8}
say("in pieces and left out:", sorted({(r["label"], r["uid"]) for r in rows if r["uid"] in pieces}))
rows = [r for r in rows if r["uid"] not in pieces]
with open(work / "laid.csv", "w") as f:
    out = csv.DictWriter(f, FIELDS, lineterminator="\n")
    out.writeheader()
    out.writerows(rows)
where = index(work)
page = Image.new("RGB", (12 * 170, 8 * 190), "white")
pen = ImageDraw.Draw(page)
for n, i in enumerate(np.random.default_rng(6).permutation(len(rows))[:96]):
    im = Image.open(io.BytesIO(read(where[rows[i]["name"]])))
    im.thumbnail((166, 166))
    page.paste(im, (n % 12 * 170, n // 12 * 190 + 18))
    pen.text((n % 12 * 170, n // 12 * 190 + 2), rows[i]["label"][:27], fill="red")
page.save(work / "laid.jpg", quality=88)
good = np.mean([ground.usable(r) for r in rows])
say(
    "SAID",
    len(rows),
    "pictures,",
    len({r["label"] for r in rows}),
    "species, outlines usable",
    round(float(good), 3),
    Counter(r["label"] for r in rows).most_common(3),
)
if good < 0.9:
    raise SystemExit("Too few outlines can be used")
say("done")
