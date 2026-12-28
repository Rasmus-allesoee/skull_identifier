"""Describe skulls that never taught, with the encoders of E018 as they are, so that only the naming step has to learn them.

Cuts every crop out with the outline model of the identifier and describes it with both halves of the pair, the ones that are shipped and the ones that never saw the development
finds. A first pass over a few photographs shows at once whether everything works. Crops of finders whom the models never saw are packed for a look by eye.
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

subprocess.run("pip install -q open_clip_torch timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image  # noqa: E402

from skullbench import gpu, ground  # noqa: E402
from skullbench.photos import Shards, index, nearby, read  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402
from skullid.outline import Outliner  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
rows = list(csv.DictReader(open(find(SETTINGS["rows"])[0])))
where, cards = index(nearby("/kaggle/input", "/tmp/photos")), torch.cuda.device_count()
rows = [r for r in rows if r["name"] in where]
say(len(rows), "photographs here,", cards, "cards")


def cut(model, name):
    im = Image.open(io.BytesIO(read(where[name]))).convert("RGB")
    im.thumbnail((1024, 1024))
    alpha = model(im)
    im.thumbnail((640, 640))
    return alpha.resize(im.size, Image.Resampling.BOX)


def outlined(names, folder):
    models = [Outliner("BiRefNet_dynamic", f"cuda:{i}") for i in range(cards)]
    folder.mkdir(parents=True, exist_ok=True)

    def part(i, models=models):
        torch.cuda.set_device(i)
        out = []
        for n in names[i::cards]:
            alpha = cut(models[i], n)
            file = folder / f"{ground.stem(n)}.png"
            alpha.save(file)
            out.append(
                dict(
                    name=n,
                    file=str(file),
                    **{k: round(v, 4) for k, v in ground.outline(alpha).items()},
                )
            )
        return out

    with ThreadPoolExecutor(cards) as pool:
        out = [r for some in pool.map(part, range(cards)) for r in some]
    del models
    torch.cuda.empty_cache()
    return out


def described(run, grey, names, masks):
    path = next(p for p in find("tuned.pt") if f"/skull-{run}/" in p)
    visual, out = tuned(gpu.visual("bioclip25", 224), path, 1.0), {}
    for way in ("photo", "alone"):
        places = [(where[n], masks.get(n) if way == "alone" or grey else None) for n in names]
        x = unit(
            gpu.embed(
                "bioclip25", visual, places, 224, Look(way == "alone", grey), 48, say=60
            ).astype(np.float32)
        )
        out[way] = unit(x[:, 0] + 0.5 * x[:, 1:].sum(1)).astype(np.float16)
    del visual
    torch.cuda.empty_cache()
    return out


def everything(some, folder):
    names = [r["name"] for r in some]
    table = outlined(names, Path("/kaggle/temp") / folder.name)
    masks = {
        r["name"]: (r["file"], 0, os.path.getsize(r["file"])) for r in table if ground.usable(r)
    }
    say(len(table), "cut out,", len(masks), "usable")
    folder.mkdir(parents=True, exist_ok=True)
    for run, grey in SETTINGS["runs"].items():
        for way, x in described(run, grey, names, masks).items():
            np.save(folder / f"{run}-{way}.npy", x)
        say("described by", run)
    json.dump(names, open(folder / "names.json", "w"))
    with open(folder / "outlines.csv", "w") as f:
        out = csv.DictWriter(f, [k for k in table[0] if k != "file"], lineterminator="\n")
        out.writeheader()
        out.writerows({k: v for k, v in r.items() if k != "file"} for r in table)


everything(rows[:40], Path("/kaggle/temp/first"))
say("the first pass works")
shards = Shards(work / "looks")
for r in rows:
    if r.get("look") == "1":
        im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
        im.thumbnail((420, 420))
        held = io.BytesIO()
        im.save(held, "JPEG", quality=88)
        shards.add(r["name"], held.getvalue())
shards.close()
everything(rows, work / "all")
say("done")
