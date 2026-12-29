"""Take Blair's renderings off their flat grey and store them like the pictures of shoot.py, so that lay.py can put them on the grounds of finds.

The same number of every skull and side is kept. Processors are enough.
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
from PIL import Image

from skullbench import ground
from skullbench.photos import Shards, index, read

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
where = index("/kaggle/input")
rows = [r for r in csv.DictReader(open(next(Path("/kaggle/input").rglob("renders.csv")))) if r["name"] in where]
count, picked = Counter(), []
for i in np.random.default_rng(37).permutation(len(rows)):
    r = rows[i]
    count[r["skull"], r["view"]] += 1
    if count[r["skull"], r["view"]] <= SETTINGS["each"]:
        picked.append(r)
say(len(rows), "renderings,", len(picked), "picked of", len({r["skull"] for r in picked}), "skulls")


def lifted(r):
    im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
    alpha = ground.keyed(im)
    box = alpha.point(lambda v: 255 * (v > 128)).getbbox()
    if not box:
        return r, None
    im.putalpha(alpha)
    im = im.crop(box)
    im.thumbnail((640, 640), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    im.save(out, "WEBP", quality=92)
    return r, out.getvalue()


shards, table = Shards(work / "renders"), []
with ProcessPoolExecutor(os.cpu_count()) as pool:
    for r, data in pool.map(lifted, picked, chunksize=16):
        if data is None:
            continue
        name = f"renders/{Path(r['name']).stem}.webp"
        shards.add(name, data)
        uid = f"blair-{r['label'].replace(' ', '-')}-{r['skull']}"
        table.append(dict(name=name, label=r["label"], kind="renders", view=r["view"], who=uid, uid=uid, trust=1.0, towards="", up=""))
shards.close()
with open(work / "shots.csv", "w") as f:
    out = csv.DictWriter(f, list(table[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(table)
say("SAID", len(table), "of", len(picked), "kept", Counter(r["label"] for r in table))
say("done")
