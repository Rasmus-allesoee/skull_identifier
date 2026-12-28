"""Photograph 3D skulls from all sides with Blender on free processors, four skulls at a time.

Reads a list of scans, fetches each model once, throws it away after its pictures are made and keeps the pictures small with a clear ground.
A species with many skulls gives fewer pictures of each, so that every species has about as many.
Keeps shots.csv with one line per picture, and a sheet to look at before anything learns from them.
"""

import csv
import glob
import io
import json
import os
import subprocess
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SETTINGS = json.loads(os.environ["JOB"])
start, work, held = time.time(), Path("/kaggle/working"), Path("/kaggle/temp/shots")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
AGENT = "skull-identifier-research/0.1 (open-source hobby research)"
needs = "libxi6 libxkbcommon0 libsm6 libxrender1 libgl1 libegl1 libxfixes3 libxxf86vm1"
for c in (
    f"apt-get update -qq; apt-get install -y -qq {needs}",
    f"{sys.executable} -m venv /tmp/blender && /tmp/blender/bin/pip install -q bpy=={SETTINGS['blender']}",
):
    done = subprocess.run(c, shell=True, capture_output=True, text=True)
    say(c[:60], done.returncode, (done.stdout + done.stderr)[-300:].strip())

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from skullbench import scan  # noqa: E402
from skullbench.photos import Shards  # noqa: E402

rows = list(csv.DictReader(open(glob.glob("/kaggle/input/**/scans.csv", recursive=True)[0])))
if SETTINGS.get("only"):
    rows = [r for r in rows if r["uid"] in SETTINGS["only"]]
by = defaultdict(list)
for i in np.random.default_rng(23).permutation(len(rows)):
    by[rows[i]["species"]].append(rows[i])
jobs = []
for species in sorted(by):
    some = by[species][: SETTINGS["skulls"]]
    views = int(np.clip(round(SETTINGS["pictures"] / len(some)), *SETTINGS["views"]))
    jobs += [(r, views) for r in some]
part, parts = SETTINGS.get("part", 0), SETTINGS.get("parts", 1)
jobs = jobs[part::parts]
say(
    len(rows),
    "scans of",
    len(by),
    "species,",
    len(jobs),
    "to photograph,",
    sum(v for _, v in jobs),
    "pictures",
)


def shot(job):
    r, views = job
    began, folder = time.time(), held / r["uid"]
    folder.mkdir(parents=True, exist_ok=True)
    model = folder / "model.glb"
    subprocess.run(
        ["curl", "-sSfL", "--retry", "4", "-A", AGENT, "-o", model, r["url"]], check=True
    )
    seed = int.from_bytes(r["uid"].encode()[:6], "big")
    command = ["/tmp/blender/bin/python", scan.__file__, model, folder, str(views), str(seed)]
    done = subprocess.run(command, capture_output=True, text=True, timeout=SETTINGS["patience"])
    model.unlink()
    if not (folder / "views.json").exists():
        raise RuntimeError((done.stdout + done.stderr)[-1500:])
    about, out = json.loads((folder / "views.json").read_text()), []
    for n, view in enumerate(about.pop("views")):
        data = io.BytesIO()
        im = Image.open(folder / f"{n:02d}.png").convert("RGBA")
        im.save(data, "WEBP", quality=92)
        (folder / f"{n:02d}.png").unlink()
        solid = np.asarray(im)[..., 3] > 128
        light = np.asarray(im)[..., :3][solid].mean() if solid.any() else 0
        line = dict(
            name=f"scans/{r['uid']}-{n:02d}.webp", label=r["species"], who=r["who"], uid=r["uid"], width=im.width, height=im.height,
            share=round(float(solid.mean()), 3), light=round(float(light)), colour=" ".join(about["colour"]), faces=about["faces"],
            towards=" ".join(map(str, view["towards"])), up=" ".join(map(str, view["up"])), distance=view["distance"],
        )  # fmt: skip
        out.append((line, data.getvalue()))
    return out, time.time() - began, model.name


shards, lines, lost = Shards(work / "scans"), [], []
with ThreadPoolExecutor(SETTINGS.get("at_once", 4)) as pool:
    waiting = {pool.submit(shot, j): j for j in jobs}
    for n, f in enumerate(as_completed(waiting), 1):
        r, views = waiting[f]
        try:
            made, took, _ = f.result()
        except Exception as e:
            lost.append(dict(uid=r["uid"], species=r["species"], why=repr(e)[-600:]))
            say("LOST", r["species"], repr(e)[-700:])
            continue
        for line, data in made:
            shards.add(line["name"], data)
            lines.append(line)
        if n <= 12 or n % 20 == 0:
            left = (time.time() - start) / n * (len(jobs) - n) / 60
            say(
                n,
                "of",
                len(jobs),
                r["species"],
                views,
                "views in",
                round(took),
                "s,",
                round(left),
                "min left",
            )
shards.close()
with open(work / "shots.csv", "w") as f:
    out = csv.DictWriter(f, list(lines[0]), lineterminator="\n")
    out.writeheader()
    out.writerows(lines)
json.dump(lost, open(work / "lost.json", "w"), indent=1)

from skullbench.photos import index, read  # noqa: E402

where = index(work)
page = Image.new("RGB", (12 * 170, 8 * 190), (120, 128, 118))
pen = ImageDraw.Draw(page)
for n, i in enumerate(np.random.default_rng(5).permutation(len(lines))[:96]):
    im = Image.open(io.BytesIO(read(where[lines[i]["name"]])))
    im.thumbnail((166, 166))
    page.paste(im, (n % 12 * 170, n // 12 * 190 + 18), im)
    pen.text((n % 12 * 170, n // 12 * 190 + 2), lines[i]["label"][:27], fill="yellow")
page.save(work / "scans.jpg", quality=88)
say(
    "SAID",
    len(lines),
    "pictures of",
    len({x["uid"] for x in lines}),
    "skulls,",
    len(lost),
    "lost",
    Counter(x["colour"] for x in lines),
)
say("done")
