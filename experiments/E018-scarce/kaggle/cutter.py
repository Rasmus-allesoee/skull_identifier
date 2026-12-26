"""Is one outline model enough for the identifier? Cuts the tested and the locked finds with each model alone.

The tested finds are then described as skulls alone by a finished run, once for every cutter and once with the voted outlines, which is the control.
The locked photographs are only cut. Nothing of them is described or scored here. The tested finds are also described mirrored and turned, to see
whether the mean of several looks names more of them.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SETTINGS = json.loads(os.environ["JOB"])
subprocess.run("pip install -q open_clip_torch timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import gpu, ground  # noqa: E402
from skullbench.photos import Shards, index, read  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402
from skullid.outline import Outliner  # noqa: E402


class Turned(Look):
    """The same looks after the photograph and its outline were mirrored or turned."""

    def __init__(self, how):
        super().__init__(alone=True)
        self.how = getattr(Image.Transpose, how)

    def __call__(self, im, alpha=None):
        return super().__call__(im.transpose(self.how), alpha and alpha.transpose(self.how))


start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
where, cards = index("/kaggle/input"), torch.cuda.device_count()
held = next(p for p in glob.glob("/kaggle/input/**/names.json", recursive=True) if f"/skull-{SETTINGS['run']}/" in p)
held = json.load(open(held))
tested = [n for n, r in zip(held["names"], held["rows"], strict=True) if r["role"] == "check"]
locked = sorted(n for n in where if n.split("/")[0] in SETTINGS["locked"])
say(len(tested), "tested", len(locked), "locked,", cards, "cards")


def cut(model, name):
    im = Image.open(io.BytesIO(read(where[name]))).convert("RGB")
    im.thumbnail((1024, 1024))
    alpha = model(im)
    im.thumbnail((640, 640))
    return alpha.resize(im.size, Image.Resampling.BOX)


masks = {"vote": {r["name"]: where[r["file"]] for p in glob.glob("/kaggle/input/**/outline-[0-9]*.csv", recursive=True) for r in csv.DictReader(open(p)) if ground.usable(r) and r["file"] in where}}
for name in SETTINGS["cutters"]:
    models, short, todo = [Outliner(name, f"cuda:{i}") for i in range(cards)], name.split("_")[1], tested + locked

    def part(i, models=models, todo=todo):
        torch.cuda.set_device(i)
        return [(n, cut(models[i], n)) for n in todo[i::cards]]

    shards, rows, folder = Shards(f"/kaggle/working/cut-{short}"), [], Path(f"/kaggle/temp/{short}")
    folder.mkdir(parents=True, exist_ok=True)
    masks[short] = {}
    with ThreadPoolExecutor(cards) as pool:
        for n, alpha in (x for some in pool.map(part, range(cards)) for x in some):
            file = folder / f"{ground.stem(n)}.png"
            alpha.save(file)
            shards.add(f"cut-{short}/{file.name}", file.read_bytes())
            rows.append(dict(name=n, file=f"cut-{short}/{file.name}", **{k: round(v, 4) for k, v in ground.outline(alpha).items()}))
            if ground.usable(rows[-1]):
                masks[short][n] = (str(file), 0, file.stat().st_size)
    shards.close()
    with open(work / f"cut-{short}.csv", "w") as f:
        out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        out.writeheader()
        out.writerows(rows)
    say(name, len(rows), "cut,", len(masks[short]), "usable")
    del models
    torch.cuda.empty_cache()

encoder = next(p for p in glob.glob("/kaggle/input/**/tuned.pt", recursive=True) if f"/skull-{SETTINGS['run']}/" in p)
visual = tuned(gpu.visual("bioclip25", 224), encoder, 1.0)


def described(some, make):
    x = gpu.embed("bioclip25", visual, [(where[n], some.get(n)) for n in tested], 224, make, 32, say=100).astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    return (x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)).astype(np.float16)


json.dump(tested, open(work / "tested.json", "w"))
for short, some in masks.items():
    np.save(work / f"alone-{short}.npy", described(some, Look(alone=True)))
    say("described with", short, sum(n in some for n in tested), "outlined")
for how in SETTINGS["turned"]:
    for way, some in (("photo", {}), ("alone", masks["vote"])):
        np.save(work / f"{way}-{how.lower()}.npy", described(some, Turned(how)))
        say("described", way, how)
say("done")
