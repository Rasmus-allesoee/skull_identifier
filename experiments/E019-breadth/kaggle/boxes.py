"""Which way of finding the skull names it best, on whole photographs of finds that nobody had filtered.

u2 is the box of the identifier so far, around what stands out most for a small model. cut is the box around the outline that the large model draws of the whole photograph. Both
crops are then cut out and described as the identifier does it, with the development encoders, by which none of these finds was ever seen.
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

subprocess.run(
    "pip install -q open_clip_torch timm kornia einops onnxruntime 2>&1 | tail -1", shell=True
)
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image, ImageOps  # noqa: E402

from skullbench import gpu, ground  # noqa: E402
from skullbench.photos import Shards, fetch  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.crop import Masker, around, propose  # noqa: E402
from skullid.looks import Look  # noqa: E402
from skullid.outline import Outliner  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work, held = time.time(), Path("/kaggle/working"), Path("/kaggle/temp/made")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
rows, cards = list(csv.DictReader(open(find("boxes.csv")[0]))), torch.cuda.device_count()
held.mkdir(parents=True)


def opened(r, data):
    return ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")


photos = {r["id"]: im for r, im in fetch(rows, "large", opened, 32) if im is not None}
rows = [r for r in rows if r["id"] in photos]
say(len(rows), "photographs")
masker = Masker(find("u2netp.onnx")[0])
with ThreadPoolExecutor(2) as pool:
    first = dict(
        zip(photos, pool.map(lambda im: propose(im, masker), photos.values()), strict=True)
    )
say("the small model is through")
models = [Outliner("BiRefNet_dynamic", f"cuda:{i}") for i in range(cards)]


def cut(model, im):
    small = im.copy()
    small.thumbnail((1024, 1024))
    alpha = model(small)
    small.thumbnail((640, 640))
    return alpha.resize(small.size, Image.Resampling.BOX)


def part(i, models=models):
    torch.cuda.set_device(i)
    out = []
    for r in rows[i::cards]:
        im = photos[r["id"]]
        whole = cut(models[i], im)
        for way, box in (("u2", first[r["id"]]), ("cut", around(whole, im.size))):
            crop = im.crop(box) if box else im
            alpha = cut(models[i], crop)
            stem = held / f"{way}-{r['id']}"
            crop.thumbnail((1024, 1024))
            crop.save(f"{stem}.jpg", quality=92)
            alpha.save(f"{stem}.png")
            out.append(
                dict(id=r["id"], way=way, box=json.dumps(box), width=im.width, height=im.height, whole=json.dumps(ground.outline(whole)), **ground.outline(alpha))
            )  # fmt: skip
    return out


with ThreadPoolExecutor(cards) as pool:
    made = [r for some in pool.map(part, range(cards)) for r in some]
del models
torch.cuda.empty_cache()
say(len(made), "crops cut out")
with open(work / "boxes-found.csv", "w") as f:
    out = csv.DictWriter(f, list(made[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(made)
shards = Shards(work / "photos")
for k, im in photos.items():
    im = im.copy()
    im.thumbnail((360, 360))
    data = io.BytesIO()
    im.save(data, "JPEG", quality=85)
    shards.add(f"photos/{k}.jpg", data.getvalue())
shards.close()
whole_file = lambda path: (path, 0, os.path.getsize(path))  # noqa: E731
for run, grey in SETTINGS["runs"].items():
    path = next(p for p in find("tuned.pt") if f"/skull-{run}/" in p)
    visual = tuned(gpu.visual("bioclip25", 224), path, 1.0)
    for way in ("photo", "alone"):
        places = []
        for r in made:
            stem = held / f"{r['way']}-{r['id']}"
            mask = ground.usable(r) and (way == "alone" or grey)
            places.append(
                (whole_file(f"{stem}.jpg"), whole_file(f"{stem}.png") if mask else None)
            )
        x = gpu.embed("bioclip25", visual, places, 224, Look(way == "alone", grey), 48, say=60)
        x = unit(x.astype(np.float32))
        np.save(
            work / f"{run}-{way}.npy", unit(x[:, 0] + 0.5 * x[:, 1:].sum(1)).astype(np.float16)
        )
    del visual
    torch.cuda.empty_cache()
    say("described by", run)
say("done")
