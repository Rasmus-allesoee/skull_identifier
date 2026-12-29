"""Fetch the skulls of figshare3d.csv from Figshare and store each as a light GLB model, so that shoot.py can photograph them. Processors are enough.

At most as many skulls of a species as the settings say. Skulls that also came from the Smithsonian stay out where that already gave enough.
Every skull gets a process of its own, large ones one after another, because some have ten million triangles and one that runs out of memory once took
135 others with it. With again only the skulls that an earlier run lost are fetched. Keeps the models, fetched.csv in the form that shoot.py reads, and what was lost.
"""

import csv
import json
import os
import subprocess
import sys
import time
import zipfile
from collections import defaultdict
from multiprocessing import Process
from pathlib import Path

pip = [sys.executable, "-m", "pip", "install", "-q", "trimesh", "fast-simplification"]
print(subprocess.run(pip, capture_output=True, text=True).stderr[-300:])
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

from skullbench import glb  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
AGENT = "skull-identifier-research/0.1 (open-source hobby research)"
start, work, held = time.time(), Path("/kaggle/working"), Path("/kaggle/temp/shapes")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
find = lambda name: next(Path("/kaggle/input").rglob(name))  # noqa: E731
label = {r["given"]: r["label"] for r in csv.DictReader(open(find("scan-names.csv")))}
smith = defaultdict(int)
for r in csv.DictReader(open(find("scans.csv"))):
    smith[label.get(r["species"], r["species"])] += 1
by = defaultdict(list)
for r in csv.DictReader(open(find("figshare3d.csv"))):
    if "USNM" in r["specimen"] and smith[label[r["given"]]] >= 4:
        continue  # the same animals again
    by[label[r["given"]]].append(r)
rng = np.random.default_rng(31)
rows = [
    some[i]
    for _, some in sorted(by.items())
    for i in rng.permutation(len(some))[: SETTINGS["skulls"]]
]
if SETTINGS.get("again"):
    gone = {x["uid"] for p in Path("/kaggle/input").rglob("lost-shapes.json") for x in json.loads(p.read_text())}
    rows = [r for r in rows if r["uid"] in gone]
if SETTINGS.get("few"):
    rows = [rows[i] for i in rng.permutation(len(rows))[: SETTINGS["few"]]]
say(len(rows), "skulls of", len({label[r["given"]] for r in rows}), "species")
held.mkdir(parents=True, exist_ok=True)


def fetched(url, to):
    subprocess.run(["curl", "-sSfL", "--retry", "4", "-A", AGENT, "-o", to, url], check=True)
    return to


archives = {}
for url in sorted({r["url"] for r in rows if r["set"] != "marsupials"}):
    archives[url] = str(fetched(url, held / f"{url.split('/')[-1]}.zip"))
    say("archive", round(os.path.getsize(archives[url]) / 1e6), "MB")


def light(r, to):
    path = held / (r["uid"] + Path(r["file"]).suffix.lower())
    if r["url"] in archives:
        with zipfile.ZipFile(archives[r["url"]]) as z:
            path.write_bytes(z.read(r["file"]))
    else:
        fetched(r["url"], path)
        time.sleep(1)
    m = trimesh.load(path, process=False, force="mesh")
    path.unlink()
    many = len(m.faces)
    corners, sides = glb.joined(np.asarray(m.vertices, float), np.asarray(m.faces, np.int64))
    data = glb.bare(corners, sides)
    (work / f"{r['uid']}.glb").write_bytes(data)
    size = " ".join(str(round(float(v), 1)) for v in np.ptp(corners, 0))
    row = dict(uid=r["uid"], species=label[r["given"]], who=r["who"], part="", source="Figshare", licence=r["licence"], millimetres=size,
                megabytes=round(len(data) / 1e6, 1), url=f"{r['uid']}.glb")  # fmt: skip
    to.write_text(json.dumps([row, many]))


out, lost, running = [], [], []
large = lambda r: float(r["megabytes"] or 0) > 100  # noqa: E731
waiting = sorted(rows, key=large)
while waiting or running:
    if waiting and (not running or len(running) < 3 and not large(waiting[0])):
        r = waiting.pop(0)
        to = held / f"{r['uid']}.json"
        p = Process(target=light, args=(r, to))
        p.start()
        running.append((r, to, p, time.time()))
        continue
    time.sleep(0.2)
    for one in list(running):
        r, to, p, since = one
        if p.is_alive() and time.time() - since < 1500:
            continue
        p.kill()
        p.join()
        running.remove(one)
        if p.exitcode or not to.exists():
            lost.append(dict(uid=r["uid"], given=r["given"], why=f"its process ended with {p.exitcode}"))
            say("LOST", r["given"], r["megabytes"], "MB, its process ended with", p.exitcode)
            continue
        row, many = json.loads(to.read_text())
        out.append(row)
        if len(out) <= 5 or len(out) % 20 == 0 or large(r):
            say(len(out), "of", len(rows), row["species"], many, "triangles,", row["megabytes"], "MB", row["millimetres"])
with open(work / "fetched.csv", "w") as f:
    w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(sorted(out, key=lambda r: r["uid"]))
json.dump(lost, open(work / "lost-shapes.json", "w"), indent=1)
say(
    "SAID",
    len(out),
    "models,",
    round(sum(r["megabytes"] for r in out)),
    "MB,",
    len(lost),
    "lost",
)
say("done")
