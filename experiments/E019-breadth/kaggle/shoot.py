"""Photograph 3D skulls from all sides with Blender on free processors, four skulls at a time.

Reads a list of scans, fetches each model once, throws it away after its pictures are made and keeps the pictures small with a clear ground.
A species with many skulls gives fewer pictures of each, so that every species has about as many.
Keeps shots.csv with one line per picture, and a sheet to look at before anything learns from them.
"""

import csv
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
BLENDER = "/tmp/blender"
needs = "libxi6 libxkbcommon0 libsm6 libxrender1 libgl1 libegl1 libxfixes3 libxxf86vm1"
for c in (
    f"apt-get update -qq; apt-get install -y -qq {needs}",
    f"{sys.executable} -m pip install -q --target {BLENDER} bpy=={SETTINGS['blender']}",
    f"PYTHONPATH={BLENDER} {sys.executable} -c 'import bpy; print(bpy.app.version_string)'",
):
    done = subprocess.run(c, shell=True, capture_output=True, text=True)
    said = (done.stdout + done.stderr).strip()
    say(c[:70], done.returncode, said[-300:])
if done.returncode:
    raise SystemExit(said[-2000:])

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from skullbench import scan  # noqa: E402
from skullbench.photos import Shards  # noqa: E402

lists = [p for n in ("scans.csv", "fetched.csv") for p in Path("/kaggle/input").rglob(n)]
rows = [r for p in lists for r in csv.DictReader(open(p)) if r["url"]]
rows = list({r["uid"]: r for r in rows}.values())  # two lists may hold the same skull
if SETTINGS.get("source"):
    rows = [r for r in rows if r["source"] == SETTINGS["source"]]
models = {p.name: p for p in Path("/kaggle/input").rglob("*.glb")}
by = defaultdict(list)
# How many skulls of a species will come in the end, since a list may still be growing
planned = {}
for p in Path("/kaggle/input").rglob("planned.csv"):
    planned |= {r["species"]: int(r["skulls"]) for r in csv.DictReader(open(p))}
for i in np.random.default_rng(23).permutation(len(rows)):
    by[rows[i]["species"]].append(rows[i])
jobs = []
for species in sorted(by):
    some = by[species][: SETTINGS["skulls"]]
    many = max(len(some), min(planned.get(species, 0), SETTINGS["skulls"]))
    views = int(np.clip(round(SETTINGS["pictures"] / many), *SETTINGS["views"]))
    jobs += [(r, views) for r in some]
# Sketchfab's models arrive in portions, and only those of the attached ones can be photographed.
jobs = [(r, v) for r, v in jobs if r["url"].startswith("http") or r["url"] in models]
if SETTINGS.get("again"):  # only the skulls that the attached earlier jobs have lost
    lists = Path("/kaggle/input").rglob("lost.json")
    lost = {x["uid"] for p in lists for x in json.loads(p.read_text())}
    jobs = [(r, v) for r, v in jobs if r["uid"] in lost]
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
    if r["url"].startswith("http"):
        curl = ["curl", "-sSfL", "--retry", "4", "-A", AGENT, "-o", model, r["url"]]
        subprocess.run(curl, check=True)
    else:
        model = models[r["url"]]
    seed = int.from_bytes(r["uid"].encode()[:6], "big")
    command = [sys.executable, scan.__file__, model, folder, str(views), str(seed)]
    command += [str(SETTINGS["long"]), str(SETTINGS["samples"])]
    env, out = os.environ | dict(PYTHONPATH=BLENDER), []
    try:
        about = scan.photographed(command, folder, SETTINGS["patience"], env=env)
    finally:
        if model.parent == folder:
            model.unlink()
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
            towards=" ".join(map(str, view["towards"])), up=" ".join(map(str, view["up"])), distance=view["distance"], seconds=view["seconds"],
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
if not lines:
    raise SystemExit("No skull could be photographed")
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
