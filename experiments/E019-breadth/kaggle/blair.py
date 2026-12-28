"""Fetch the photographs and renderings of Blair and others (2025, CC BY 4.0) and show what is in them.

Keeps one list of all pictures and sheets to look at. With "keep" every picture is also stored smaller with its species, skull and side, so that the slow server is never asked again.
"""

import csv
import io
import json
import os
import random
import re
import subprocess
import threading
import time
import zipfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from functools import partial

from PIL import Image, ImageDraw

from skullbench.photos import Shards

SETTINGS = json.loads(os.environ["JOB"])
start, held = time.time(), "/kaggle/temp"
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
os.makedirs(held, exist_ok=True)
rng = random.Random(3)
NAMES = {"Martes-pennanti": "Pekania pennanti", "Neovison-vison": "Neogale vison"}
# Every skull was turned in 18 steps at each height, and the renderings follow the same order.
STEPS = [
    *(("D", 0, a) for a in range(0, 360, 20)),
    *(("D", 30, a) for a in range(10, 360, 20)),
    *(("D", 60, a) for a in range(0, 360, 20)),
    ("D", 90, 0),
    *(("V", 30, a) for a in range(10, 360, 20)),
    *(("V", 60, a) for a in range(0, 360, 20)),
    ("V", 90, 0),
]


def about(path):
    """Species, skull and direction of view, read from the file name."""
    folder, name = path.split("/")[-2:]
    label = NAMES.get(folder, folder.replace("-", " "))
    if m := re.search(r"_([^_]+)_(\d+)_([DV])_(\d{3})[^_]*$", name):
        skull, turned, height, turn = m[1], m[3], int(m[2]), int(m[4])
    else:
        skull, n = re.fullmatch(r"(.+)-(\d{4})\.png", name).groups()
        skull, (turned, height, turn) = skull.removeprefix(folder + "-"), STEPS[int(n) - 1]
    lateral = 45 <= turn % 180 <= 135
    side = height == 0 or (height == 30 and lateral)
    view = "side" if side else "above" if turned == "D" else "below"
    return dict(label=label, skull=skull, turned=turned, height=height, turn=turn, view=view)


mine = threading.local()  # a zip file may only be read by one thread at a time


def smaller(archive, path):
    """The picture at a size that is enough for every encoder. Renderings keep their clear ground."""
    if getattr(mine, "archive", None) != archive:
        mine.archive, mine.z = archive, zipfile.ZipFile(archive)
    im = Image.open(io.BytesIO(mine.z.read(path)))
    clear, held = im.mode == "RGBA", io.BytesIO()
    im = im if clear else im.convert("RGB")
    im.thumbnail((SETTINGS["long"],) * 2, Image.Resampling.LANCZOS)
    im.save(held, "WEBP" if clear else "JPEG", quality=90)
    return held.getvalue()


for name in SETTINGS["files"]:
    path = f"{held}/{name}"
    url = f"https://zenodo.org/records/15038538/files/{name}?download=1"
    subprocess.run(
        [
            "curl",
            "-sSL",
            "--retry",
            "5",
            "-C",
            "-",
            "-A",
            "skull-identifier-research/0.1 (open-source hobby research)",
            "-o",
            path,
            url,
        ],
        check=True,
    )
    say(name, os.path.getsize(path) // 10**6, "MB")
    z = zipfile.ZipFile(path)
    pictures = [
        i.filename
        for i in z.infolist()
        if re.search(r"\.(jpe?g|png|tiff?)$", i.filename, re.I) and "__MACOSX" not in i.filename
    ]
    with open(f"/kaggle/working/{name}.csv", "w") as f:
        csv.writer(f, lineterminator="\n").writerows([("name",), *((p,) for p in pictures)])
    groups = defaultdict(list)
    for p in pictures:
        groups[os.path.dirname(p)].append(p)
    say(
        len(pictures),
        "pictures in",
        len(groups),
        "folders",
        Counter({k: len(v) for k, v in groups.items()}).most_common(40),
        pictures[:5],
        rng.sample(pictures, min(12, len(pictures))),
    )
    some = rng.sample(pictures, min(96, len(pictures)))
    page = Image.new("RGB", (12 * 170, 8 * 190), "white")
    pen = ImageDraw.Draw(page)
    for n, p in enumerate(some):
        im = Image.open(io.BytesIO(z.read(p)))
        if n < 5:
            say(p, im.size, im.mode)
        im = im.convert("RGB")
        im.thumbnail((166, 166))
        page.paste(im, (n % 12 * 170, n // 12 * 190 + 18))
        pen.text((n % 12 * 170, n // 12 * 190 + 2), p[-28:], fill="red")
    page.save(f"/kaggle/working/{name}.jpg", quality=85)
    if SETTINGS.get("keep"):
        kind = name.split(".")[0].split("_")[0]
        rows, shards = [], Shards(f"/kaggle/working/{kind}")
        with ThreadPoolExecutor(4) as pool:
            for p, data in zip(
                pictures, pool.map(partial(smaller, path), pictures), strict=True
            ):
                own = f"{kind}/{os.path.basename(p)}"
                shards.add(own, data)
                rows.append(dict(name=own, kind=kind, **about(p)))
                if len(rows) % 2000 == 0:
                    say(len(rows), "kept")
        shards.close()
        with open(f"/kaggle/working/{kind}.csv", "w") as f:
            out = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(rows)
        say(kind, len(rows), Counter(r["view"] for r in rows))
    os.remove(path)
say("done")
