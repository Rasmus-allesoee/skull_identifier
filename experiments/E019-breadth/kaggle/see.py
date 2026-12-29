"""Describe laid pictures with the encoders of E018, the photograph and the skull alone. Nothing but the encoders runs here, to spare the graphics cards.

Two cards describe about 13 pictures a second with one encoder. A table wanted.csv with label and most keeps to some names, and to so many pictures of each, taken
from its skulls in turn. Pictures of finds are always described.
"""

import csv
import glob
import json
import os
import subprocess
import time
from collections import Counter
from pathlib import Path

subprocess.run("pip install -q open_clip_torch timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402

from skullbench import gpu, ground  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, folder = time.time(), Path("/kaggle/working/all")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
where = index(nearby("/kaggle/input", "/tmp/photos"))
rows = [r for p in find("laid.csv") for r in csv.DictReader(open(p)) if r["name"] in where]
limits = {r["label"]: int(r["most"]) for p in find("wanted.csv") for r in csv.DictReader(open(p))}
if limits:
    count, turn, places = Counter(), Counter(), []
    for i in np.random.default_rng(29).permutation(len(rows)):
        turn[rows[i].get("uid") or rows[i]["name"]] += 1
        places.append((turn[rows[i].get("uid") or rows[i]["name"]], int(i)))
    keep = []
    for _, i in sorted(places):
        r = rows[i]
        key = r["label"], r["kind"]
        count[key] += 1
        if r["kind"] not in ("scans", "types") or count[key] <= limits.get(r["label"], 0):
            keep.append(i)
    rows = [rows[i] for i in sorted(keep)]
say(len(rows), "pictures of", len({r["label"] for r in rows}), "names are wanted")
if "few" in SETTINGS:  # a rehearsal on a free processor
    rows = [rows[i] for i in np.linspace(0, len(rows) - 1, SETTINGS["few"]).astype(int)]
say(Counter(r["kind"] for r in rows), "of", len({r["label"] for r in rows}), "names")
folder.mkdir()
json.dump([r["name"] for r in rows], open(folder / "names.json", "w"))
say(len(rows), "pictures")
for run, grey in SETTINGS["runs"].items():
    path = next(p for p in find("tuned.pt") if f"/skull-{run}/" in p)
    visual = tuned(gpu.visual("bioclip25", 224), path, 1.0)
    for way in ("photo", "alone"):
        places = [
            (where[r["name"]], where[r["name"].replace(".jpg", ".png")] if ground.usable(r) and (way == "alone" or grey) else None)
            for r in rows
        ]  # fmt: skip
        x = gpu.embed("bioclip25", visual, places, 224, Look(way == "alone", grey), 48, say=60)
        x = unit(x.astype(np.float32))
        x = unit(x[:, 0] + 0.5 * x[:, 1:].sum(1))
        if not np.isfinite(x).all():
            raise SystemExit(f"Broken numbers from {run}")
        np.save(folder / f"{run}-{way}.npy", x.astype(np.float16))
    del visual
    torch.cuda.empty_cache()
    say("described by", run)
say("done")
