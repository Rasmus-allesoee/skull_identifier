"""Find and cut out the skull on whole photographs as the identifier does, on processors. Both opinions on where the skull is are kept, for see.py to describe."""

import csv
import glob
import io
import json
import os
import subprocess
import time
from pathlib import Path

subprocess.run("pip install -q timm kornia einops onnxruntime 2>&1 | tail -1", shell=True)
from PIL import Image, ImageDraw, ImageOps  # noqa: E402

from skullbench import ground  # noqa: E402
from skullbench.photos import Shards, fetch  # noqa: E402
from skullid.crop import Masker, around, overlap, propose  # noqa: E402
from skullid.outline import Outliner  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
rows = list(csv.DictReader(open(find(SETTINGS["list"])[0])))


def opened(r, data):
    return ImageOps.exif_transpose(Image.open(io.BytesIO(data))).convert("RGB")


photos = {r["id"]: im for r, im in fetch(rows, "large", opened, 8) if im is not None}
masker, model = Masker(find("u2netp.onnx")[0]), Outliner("BiRefNet_dynamic", "cpu")
say(len(photos), "of", len(rows), "photographs")


def cut(im):
    small = im.copy()
    small.thumbnail((1024, 1024))
    alpha = model(small)
    small.thumbnail((640, 640))
    return alpha.resize(small.size, Image.Resampling.BOX)


shards, made, tiles = Shards(work / "cut"), [], []
for r in rows:
    if r["id"] not in photos:
        continue
    im = photos[r["id"]]
    small, large = propose(im, masker), around(cut(im), im.size)
    boxes = dict(cut=large)
    if small and large and overlap(small, large) < SETTINGS["second"]:
        boxes["u2"] = small
    for way, box in boxes.items():
        crop = im.crop(box) if box else im.copy()
        alpha = cut(crop)
        crop.thumbnail((1024, 1024))
        stem = f"{SETTINGS['kind']}/{way}-{r['id']}"
        for ending, picture, kind in ((".jpg", crop, "JPEG"), (".png", alpha, "PNG")):
            data = io.BytesIO()
            picture.save(data, kind, quality=92)
            shards.add(stem + ending, data.getvalue())
        made.append(
            dict(name=stem + ".jpg", kind=SETTINGS["kind"], label=r["label"], view="", world="finds", who=r["record"], record=r["record"], trust=0,
                 **{k: round(v, 4) for k, v in ground.outline(alpha).items()})
        )  # fmt: skip
        crop.thumbnail((166, 166))
        tiles.append((crop, f"{way} {r['label'][:22]}"))
    say(len(made), "crops of", r["label"])
shards.close()
with open(work / "laid.csv", "w") as f:
    out = csv.DictWriter(f, list(made[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(made)
page = Image.new("RGB", (12 * 170, (len(tiles) + 11) // 12 * 190), "white")
pen = ImageDraw.Draw(page)
for n, (im, words) in enumerate(tiles):
    page.paste(im, (n % 12 * 170, n // 12 * 190 + 18))
    pen.text((n % 12 * 170, n // 12 * 190 + 2), words, fill="red")
page.save(work / "cut.jpg", quality=88)
say("done")
