"""Fetch the 3D skulls that were judged good from Sketchfab and pass them on to private storage on Kaggle in portions.

fetch3d.py          goes on where it stopped, one model at a time
fetch3d.py later    the same when the day's share is known to be used, hands over the portion and asks in two hours
The token lies in ~/.skull/sketchfab and is never printed. Pictures inside a model are shrunk first and bare shapes get at most 400,000 triangles. A portion is removed here once Kaggle has it.
Sketchfab allows an account about 300 models a day. When it says so, the portion so far is passed on and one question every two hours is all it hears from us.
Every model gets one line in runs/E019/models/fetched.csv, in the form that kaggle/shoot.py reads.
"""

import csv
import json
import os
import random
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path

import requests

from skullbench.glb import lighter, thinned

HERE = Path("runs/E019/models")
AGENT = "skull-identifier-research/0.1 (open-source hobby research)"
EACH, PORTION, HEAVY, ROOM = 8, 2.5e9, 260e6, 5e9
FIELDS = [
    "uid",
    "species",
    "who",
    "part",
    "source",
    "licence",
    "millimetres",
    "megabytes",
    "url",
]
KEY = (Path.home() / ".skull/sketchfab").read_text().strip()
say = lambda *a: print(time.strftime("%H:%M"), *a, flush=True)  # noqa: E731


class Enough(Exception):
    """The server wants no more questions today."""


def asked(uid, waits=(60, 300, 0)):
    """Where the model may be fetched for the next five minutes. Waits a little when the server asks for it."""
    for wait in waits:
        r = requests.get(
            f"https://api.sketchfab.com/v3/models/{uid}/download",
            headers={"Authorization": "Token " + KEY, "User-Agent": AGENT},
            timeout=60,
        )
        if r.status_code != 429:
            break
        time.sleep(wait)
    if r.status_code == 429:
        raise Enough
    if r.status_code != 200:
        raise RuntimeError(f"Sketchfab answered {r.status_code}")
    return r.json()


def passed_on(folder, n):
    """Store a portion privately. Only after Kaggle says so may it be removed here."""
    name = f"skull-e19-models-{n}"
    tool = os.environ.get("KAGGLE_CLI", ".local/kaggle/bin/kaggle")
    said = subprocess.run([tool, "config", "view"], capture_output=True, text=True).stdout
    owner = next(x.split(": ")[1].strip() for x in said.splitlines() if "username" in x)
    about = dict(
        title=name.replace("-", " "), id=f"{owner}/{name}", licenses=[dict(name="other")]
    )
    (folder / "dataset-metadata.json").write_text(json.dumps(about))
    done = subprocess.run(
        [tool, "datasets", "create", "-p", str(folder)], capture_output=True, text=True
    )
    if done.returncode or "being created" not in done.stdout:
        raise SystemExit((done.stdout + done.stderr).replace(owner, "ME")[-600:])
    for _ in range(60):
        time.sleep(20)
        ready = subprocess.run(
            [tool, "datasets", "status", f"{owner}/{name}"], capture_output=True, text=True
        )
        if "ready" in ready.stdout:
            break
    else:
        raise SystemExit("Kaggle never said that the portion is ready")
    listed = subprocess.run(
        [tool, "datasets", "files", f"{owner}/{name}", "--page-size", "200"],
        capture_output=True,
        text=True,
    ).stdout
    if listed.count(".glb") < len(list(folder.glob("*.glb"))):
        raise SystemExit("Kaggle does not list every model of the portion")
    shutil.rmtree(folder)
    say("portion", n, "is on Kaggle")


def wanted():
    """At most EACH skulls of a species. All get their first skull before any gets a second."""
    rows = [
        r
        for r in csv.DictReader(open("results/E019/models3d-look.csv"))
        if r["verdict"] == "good"
    ]
    by = defaultdict(list)
    for r in rows:
        by[r["species"]].append(r)
    rng, out = random.Random(31), []
    for k in sorted(by):
        rng.shuffle(by[k])
        out += list(enumerate(by[k][:EACH]))
    return [r for _, r in sorted(out, key=lambda x: (x[0], len(by[x[1]["species"]])))]


def main():
    meta = {r["uid"]: r for r in csv.DictReader(open("results/E019/models3d.csv"))}
    path, new = HERE / "fetched.csv", not (HERE / "fetched.csv").exists()
    kept = (
        []
        if new
        else [r for r in csv.DictReader(open(path)) if not r["part"].startswith("lost")]
    )
    done = {r["uid"] for r in kept}
    if not new:  # what was lost is asked for again
        with open(path, "w", newline="") as f:
            again = csv.DictWriter(f, FIELDS, lineterminator="\n")
            again.writeheader()
            again.writerows(kept)
    jobs = [r for r in wanted() if r["uid"] not in done]
    n = len(list(HERE.glob("portion-*.done")))
    folder, start, had = HERE / f"portion-{n}", time.time(), 0
    folder.mkdir(exist_ok=True)
    out = open(path, "a", newline="")
    w = csv.DictWriter(out, FIELDS, lineterminator="\n")
    if new:
        w.writeheader()
    used = "later" in sys.argv
    say(len(jobs), "models to fetch,", len(done), "were fetched before")

    def passed():
        nonlocal n, folder
        out.flush()
        passed_on(folder, n)
        (HERE / f"portion-{n}.done").touch()
        n += 1
        folder = HERE / f"portion-{n}"
        folder.mkdir(exist_ok=True)

    def patient(uid):
        """Hands over what there is and comes back every two hours once the day's share is used."""
        nonlocal used
        try:
            if used:
                raise Enough
            return asked(uid)
        except Enough:
            say("the day's share is used, asking again every two hours")
            used = False
        if len(list(folder.glob("*.glb"))) >= 10:
            passed()
        while True:
            time.sleep(7200)
            try:
                about = asked(uid, (0,))
                say("Sketchfab lets us go on")
                return about
            except Enough:
                continue

    for i, r in enumerate(jobs, 1):
        if shutil.disk_usage(".").free < ROOM:
            raise SystemExit("Too little room on this Mac")
        line = dict(uid=r["uid"], species=r["species"], who=r["uid"], part="", source="Sketchfab",
                    licence=meta[r["uid"]]["licence"], millimetres="", megabytes=0, url="")  # fmt: skip
        try:
            about = patient(r["uid"])["glb"]
            if about["size"] > HEAVY:
                line["part"] = "too heavy"
            else:
                got = requests.get(about["url"], headers={"User-Agent": AGENT}, timeout=300)
                got.raise_for_status()
                data = thinned(lighter(got.content))
                (folder / f"{r['uid']}.glb").write_bytes(data)
                line |= dict(megabytes=round(len(data) / 1e6, 1), url=f"{r['uid']}.glb")
                had += len(got.content)
        except (requests.RequestException, RuntimeError, KeyError, ValueError) as e:
            line["part"] = "lost, " + type(e).__name__
            say(r["species"], repr(e)[:100].replace(KEY, "***"))
        w.writerow(line)
        out.flush()
        if i % 25 == 0 or i == len(jobs):
            left = (time.time() - start) / i * (len(jobs) - i) / 60
            size = sum(p.stat().st_size for p in folder.glob("*.glb"))
            say(
                i,
                "of",
                len(jobs),
                round(had / 1e9, 1),
                "GB fetched, portion",
                round(size / 1e9, 1),
                "GB,",
                round(left),
                "min left",
            )
            if size > PORTION or i == len(jobs):
                passed()
        time.sleep(2)
    say("done")


if __name__ == "__main__":
    main()
