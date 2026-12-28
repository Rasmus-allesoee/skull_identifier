"""Fetch the photographs and renderings of Blair and others (2025, CC BY 4.0) and show what is in them.

Keeps one list of all pictures, sheets to look at and, when the settings name a pattern for species and skull, small copies of some pictures per skull.
"""

import csv
import io
import json
import os
import random
import re
import subprocess
import time
import zipfile
from collections import Counter, defaultdict

from PIL import Image, ImageDraw

SETTINGS = json.loads(os.environ["JOB"])
start, held = time.time(), "/kaggle/temp"
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
os.makedirs(held, exist_ok=True)
rng = random.Random(3)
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
    if not SETTINGS.get("keep"):
        os.remove(path)
say("done")
