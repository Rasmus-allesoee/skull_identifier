"""Describe laid pictures with the encoders of E018, the photograph and the skull alone. Nothing but the encoders runs here, to spare the graphics cards."""

import csv
import glob
import json
import os
import subprocess
import time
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
