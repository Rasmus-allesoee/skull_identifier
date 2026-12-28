"""Describe photographs and renderings of Blair and others with the encoders of E018, for the naming step.

Every skull gives the same number of pictures from each side. A photograph is cut out with the outline model of the identifier. A rendering lies on one flat grey, is cut out by that colour and is
used twice, on an even ground and on the empty ground of a find with the light of what lay there. Everything is cropped as the identifier crops, and sheets are kept to look at.
"""

import csv
import glob
import io
import json
import os
import subprocess
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

subprocess.run("pip install -q open_clip_torch timm kornia einops 2>&1 | tail -1", shell=True)
import numpy as np  # noqa: E402
import torch  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from skullbench import gpu, ground  # noqa: E402
from skullbench.photos import index, nearby, read  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402
from skullid.outline import Outliner  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start, work, held = time.time(), Path("/kaggle/working"), Path("/kaggle/temp/made")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731
rows = [
    r
    for kind in SETTINGS.get("kinds", ["photos", "renders"])
    for r in csv.DictReader(open(find(f"{kind}.csv")[0]))
]
where, cards = index(nearby("/kaggle/input", "/tmp/photos")), torch.cuda.device_count()
grounds = [r for r in csv.DictReader(open(find("grounds.csv")[0])) if r["file"] in where]
rng, some = np.random.default_rng(19), defaultdict(list)
for i in rng.permutation(len(rows)):
    r = rows[i]
    if r["name"] in where:
        some[r["kind"], r["label"], r["skull"], r["view"]].append(r)
picked = [r for k in sorted(some) for r in some[k][: SETTINGS["each"]]]
say(len(rows), "pictures,", len(picked), "picked,", len(grounds), "grounds,", cards, "cards")


def close(im, alpha, margin=0.06):
    """The skull with a little ground around it."""
    box = alpha.point(lambda v: 255 * (v > 128)).getbbox() or (0, 0, *im.size)
    pad = int(margin * max(box[2] - box[0], box[3] - box[1]))
    box = (
        max(box[0] - pad, 0), max(box[1] - pad, 0),
        min(box[2] + pad, im.width), min(box[3] + pad, im.height),
    )  # fmt: skip
    return im.crop(box), alpha.crop(box)


def kept(kind, r, im, alpha):
    im, alpha = close(im, alpha)
    im.thumbnail((640, 640))
    alpha = alpha.resize(im.size, Image.Resampling.BOX)
    stem = held / kind / Path(r["name"]).stem
    stem.parent.mkdir(parents=True, exist_ok=True)
    im.convert("RGB").save(f"{stem}.jpg", quality=92)
    alpha.save(f"{stem}.png")
    return dict(
        name=f"{kind}/{Path(r['name']).stem}.jpg", kind=kind, file=str(stem), label=r["label"],
        view=r["view"], who=r["skull"], **{k: round(v, 4) for k, v in ground.outline(alpha).items()},
    )  # fmt: skip


def photographs(some):
    models = [Outliner("BiRefNet_dynamic", f"cuda:{i}") for i in range(cards)]

    def part(i, models=models):
        torch.cuda.set_device(i)
        out = []
        for r in some[i::cards]:
            im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
            out.append(kept("photos", r, im, models[i](im)))
        return out

    with ThreadPoolExecutor(cards) as pool:
        out = [r for x in pool.map(part, range(cards)) for r in x]
    del models
    torch.cuda.empty_cache()
    return out


def rendering(job):
    r, seed = job
    rng = np.random.default_rng([19, seed])
    im = Image.open(io.BytesIO(read(where[r["name"]]))).convert("RGB")
    skull, alpha = close(im, ground.keyed(im), 0.1)
    out = [
        kept("even", r, ground.laid(skull, alpha, ground.quiet(skull.size, rng), rng), alpha)
    ]
    g = grounds[rng.integers(len(grounds))]
    under = ground.piece(
        Image.open(io.BytesIO(read(where[g["file"]]))).convert("RGB"), skull.size, rng
    )
    wanted = [float(g[k]) for k in ("red", "green", "blue", "spread")]
    skull = ground.dyed(skull, ground.tint(skull, alpha), wanted, rng.uniform(0.3, 1.0))
    return [*out, kept("found", r, ground.laid(skull, alpha, under, rng), alpha)]


def sheet(kind, some):
    page = Image.new("RGB", (12 * 170, 8 * 190), "white")
    pen = ImageDraw.Draw(page)
    for n, r in enumerate(some):
        im = Image.open(r["file"] + ".jpg")
        im.thumbnail((166, 166))
        page.paste(im, (n % 12 * 170, n // 12 * 190 + 18))
        pen.text(
            (n % 12 * 170, n // 12 * 190 + 2), f"{r['label'][:20]} {r['view']}", fill="red"
        )
    page.save(work / f"{kind}.jpg", quality=85)


made = photographs(
    [r for r in picked if r["kind"] == "photos"]
)  # none when only renderings are asked for
say(len(made), "photographs cut out")
with ThreadPoolExecutor(4) as pool:
    jobs = [(r, i) for i, r in enumerate(picked) if r["kind"] == "renders"]
    made += [r for two in pool.map(rendering, jobs) for r in two]
say(
    len(made),
    "pictures",
    Counter(r["kind"] for r in made),
    Counter(ground.usable(r) for r in made),
)
for kind in sorted({r["kind"] for r in made}):
    mine = [r for r in made if r["kind"] == kind]
    sheet(kind, [mine[i] for i in rng.permutation(len(mine))[:96]])
    # In the first run no rendering was cut out, and only the sheet showed it
    if np.mean([ground.usable(r) for r in mine]) < 0.9:
        raise SystemExit(f"Too few outlines of {kind} can be used")
folder = work / "all"
folder.mkdir()
json.dump([r["name"] for r in made], open(folder / "names.json", "w"))
fields = ["name", "kind", "label", "view", "world", "who", "record", "trust"]
with open(work / "blair.csv", "w") as f:
    out = csv.DictWriter(f, fields, lineterminator="\n", extrasaction="ignore")
    out.writeheader()
    for r in made:
        out.writerow(r | dict(world="museums", record=r["who"], trust=SETTINGS["trust"]))
whole = lambda path: (path, 0, os.path.getsize(path))  # noqa: E731
for run, grey in SETTINGS["runs"].items():
    path = next(p for p in find("tuned.pt") if f"/skull-{run}/" in p)
    visual = tuned(gpu.visual("bioclip25", 224), path, 1.0)
    for way in ("photo", "alone"):
        places = [
            (
                whole(r["file"] + ".jpg"),
                whole(r["file"] + ".png")
                if ground.usable(r) and (way == "alone" or grey)
                else None,
            )
            for r in made
        ]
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
