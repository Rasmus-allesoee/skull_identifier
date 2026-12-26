"""Several trainings in a row on one TPU or on graphics cards, each described, named and scored like a run of free.py and worth.py.

base holds what all arms share and arms what each one changes. Everything of an arm lands in a folder of its own, and what is finished stays when a later arm
fails or the time runs out. No pasted picture teaches the naming step. With everyone, the development finds teach too and the scores mean nothing. later names the
locked sets that are described for the confirmation. They are never named here, and cut is the one outline model of the identifier that cut them.
"""

import csv
import glob
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

SETTINGS = json.loads(os.environ["JOB"])
start, work = time.time(), Path("/kaggle/working")
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
if SETTINGS.get("install"):
    subprocess.run(f"pip install -q {SETTINGS['install']} 2>&1 | tail -2", shell=True)
subprocess.run("pip install -q open_clip_torch 2>&1 | tail -1", shell=True)
from skullbench import ground, wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402
from skullid.species import SPECIES, family  # noqa: E402

here = os.environ | dict(PYTHONPATH=str(work / "code"), OMP_NUM_THREADS="1", TF_CPP_MIN_LOG_LEVEL="3") | SETTINGS.get("env", {})
# These describe one worker for every chip, while one process drives all chips here. They go when the machine refuses to start with them.
ALONE = ("TPU_PROCESS_ADDRESSES", "CLOUD_TPU_TASK_ID", "TPU_WORKER_HOSTNAMES", "TPU_WORKER_ID")
say("set by the machine", {k: v for k, v in os.environ.items() if k.startswith(("TPU", "CLOUD_TPU", "PJRT", "XLA"))})
CARDS = len(subprocess.run("nvidia-smi -L", shell=True, capture_output=True, text=True).stdout.splitlines())
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
find = lambda name: sorted(glob.glob(f"/kaggle/input/**/{name}", recursive=True))  # noqa: E731


def run(what, settings, folder):
    """One step on the chips or cards in a process of its own. True when it worked."""
    path = folder / f"{what}.json"
    if CARDS:  # there a batch belongs to one card
        settings = settings | dict(batch=settings["batch"] // CARDS)
        python = ["torchrun", f"--nproc_per_node={CARDS}"] if what == "train" else [sys.executable]
        command = [*python, "-m", "skullbench." + dict(train="tune", describe="gpu")[what], str(path)]
    else:
        command = [sys.executable, "-m", "skullbench.chips", what, str(path)]
    path.write_text(json.dumps(settings))
    with subprocess.Popen(command, env=here, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as p:
        for line in p.stdout:
            if "Warning" not in line and "warn" not in line:
                print(line[:600], end="", flush=True)
    path.unlink()
    return p.returncode == 0


images = str(nearby("/kaggle/input", "/tmp/photos"))
where = index(images)
say(len(where), "files here", shutil.disk_usage("/tmp").free // 10**9, "GB left,", shutil.disk_usage("/dev/shm").free // 10**9, "GB shared,", os.cpu_count(), "cores")
everything = [r for r in csv.DictReader(open(find("full.csv")[0])) if r["name"] in where]
if SETTINGS.get("rows_most"):  # a rehearsal
    count, some = Counter(), []
    for i in np.random.default_rng(0).permutation(len(everything)):
        r = everything[i]
        key = (r["label"] if r["label"] in SPECIES else "", r["view"], r["world"], r["role"])
        count[key] += 1
        some += [r] * (count[key] <= SETTINGS["rows_most"])
    everything = some
drawn = {kind: [r for p in find(f"{kind}-[0-9]*.csv") for r in csv.DictReader(open(p))] for kind in ("outline", "ground")}
masks = {r["name"]: where[r["file"]] for r in drawn["outline"] if ground.usable(r) and r["file"] in where}
cuts = {r["name"]: where[r["file"]] for p in find(f"cut-{SETTINGS.get('cut')}.csv") for r in csv.DictReader(open(p)) if ground.usable(r)}
later = sorted(n for n in where if n.split("/")[0] in SETTINGS.get("later", []))
if later and not cuts:
    sys.exit("The locked photographs were not cut")
masks |= {n: cuts[n] for n in later if n in cuts}
masks = {n: m for n, m in masks.items() if n not in later or n in cuts}
truth = json.load(open(find("truth.json")[0]))
ways = sorted(n for n in where if n.startswith("ways2/"))[: SETTINGS.get("ways_most")]
say(len(everything), "rows", len(masks), "outlines", len(ways), "pictures of the ground test")
THREE = ("Vulpes vulpes", "Meles meles", "Martes foina")
names, families = sorted(SPECIES), {k: family(k) for k in SPECIES}


def tables(settings, folder):
    """The photographs of one arm and what may be laid under them, as files for the training."""
    away = settings.get("away", [])
    rows = [r for r in everything if not (r["role"] == "teach" and r["world"] == "finds" and r["label"] in away)]
    for a, b in settings.get("same", {}).items():
        there = next(r for r in rows if r["label"] == b)
        rows = [r | {k: there[k] for k in ("label", "genus", "family")} if r["label"] == a else r for r in rows]
    if settings.get("everyone"):  # once the settings are frozen
        rows = rows + [r | dict(role="teach") for r in rows if r["role"] == "check"]
    teach = {r["name"] for r in rows if r["role"] == "teach"} - {r["name"] for r in rows if r["role"] == "check"}
    some = dict(teach=rows, outlines=drawn["outline"], grounds=[r for r in drawn["ground"] if r["name"] in teach])
    for name, table in some.items():
        with open(folder / f"{name}.csv", "w") as f:
            out = csv.DictWriter(f, list(table[0]))
            out.writeheader()
            out.writerows(table)
    return rows


def named(fitted, x):
    return wide.named(fitted, wide.scores(fitted, x), names)


def scored(settings, folder, rows, seen, tested):
    """Learn the naming step for each way of looking and name the development finds and the pictures on new grounds."""
    label, view, world, role = (np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role"))
    trust, out = np.array([float(r["trust"]) for r in rows]), []
    listed = np.isin(label, names)
    check, strangers = (role == "check") & listed & (world == "finds"), (role == "check") & ~listed
    some = (role == "teach") | ((role == "check") & bool(settings.get("everyone")))
    few = np.isin(label[check], SETTINGS["scarce"])
    of, kind = (np.array(v) for v in zip(*(n.split("/")[1].rsplit(".", 1)[0].rsplit("-", 1) for n in ways), strict=True))
    right = np.array([truth[s] for s in of])
    for way in ("photo", "alone", "both"):
        x, y = seen[way], tested[way]
        fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some], **settings.get("fit", {}))
        species, sides = zip(*fitted["keys"], strict=True)
        arrays = dict(centre=fitted["style"][0], matrix=fitted["style"][1], directions=fitted["directions"], offsets=fitted["offsets"])
        np.savez(folder / f"model-{way}.npz", names=np.array(species), sides=np.array(sides), blend=16.0, **{k: v.cpu().numpy() for k, v in arrays.items()})
        found, other = named(fitted, x[check])
        np.save(folder / f"found-{way}.npy", found.astype(np.float32))
        guess = np.array(names)[found.argmax(1)]
        row = dict(way=way, **wide.tally(label[check], view[check], guess, families), scarce=int((guess == label[check])[few].sum()), three=int((guess == label[check])[np.isin(label[check], THREE)].sum()))
        if strangers.any():
            row |= wide.refusal(found, other, *named(fitted, x[strangers]))
        said = np.array(names)[named(fitted, y)[0].argmax(1)]
        row |= {k: int((said == right)[kind == k].sum()) for k in ("own", "other", "unseen", "grey")}
        row["each"] = {k: [int((guess[label[check] == k] == k).sum()), int((label[check] == k).sum()), int((guess[label[check] != k] == k).sum())] for k in names}
        out.append(row)
        say("SCORE", folder.name, json.dumps({k: round(v, 4) for k, v in row.items() if isinstance(v, (int, float))} | dict(way=way)))
    json.dump(out, open(folder / "scores.json", "w"), indent=1)


for name, change in SETTINGS["arms"].items():
    if time.time() - start > SETTINGS["stop"]:
        say("no time left for", name)
        continue
    settings, folder = SETTINGS["base"] | change, work / name
    folder.mkdir(exist_ok=True)
    rows = tables(settings, folder)
    say("ARM", name, change)
    paths = dict(table=str(folder / "teach.csv"), images=images, outlines=str(folder), out=str(folder))
    if not run("train", settings | paths, folder):
        say("FAILED", name, "while it learned")
        if not any((work / n / "tuned.pt").exists() for n in SETTINGS["arms"]) and any(k in here for k in ALONE):
            here = {k: v for k, v in here.items() if k not in ALONE}
            say("once more without", ALONE)
            if not run("train", settings | paths, folder):
                continue
        else:
            continue
    say("learned", name)
    once = {}
    for r in rows:  # a development photograph that also teaches is described once
        once.setdefault(r["name"], r)
    rows = list(once.values())
    rows = [r for r, k in zip(rows, wide.share(rows, settings["most"]), strict=True) if k]
    all_names = [r["name"] for r in rows] + ways + later
    lists = [
        dict(file=str(folder / f"looks-{way}.npy"), alone=way == "alone", places=[(where[n], masks.get(n) if way == "alone" or settings.get("grey") else None) for n in all_names])
        for way in ("photo", "alone")
    ]
    if not run("describe", dict(lists=lists, encoder=settings["encoder"], size=settings["size"], tuned=str(folder / "tuned.pt"), batch=settings.get("look", 128), grey=settings.get("grey", False)), folder):
        say("FAILED", name, "while it described")
        continue
    seen = {}
    for way in ("photo", "alone"):  # whole and two close-ups, weighted as in the identifier
        x = unit(np.load(folder / f"looks-{way}.npy").astype(np.float32))
        x = unit(x[:, 0] + 0.5 * x[:, 1:].sum(1))
        seen[way], unseen = x[: len(rows) + len(ways)], x[len(rows) + len(ways) :]
        (folder / f"looks-{way}.npy").unlink()
        np.save(folder / f"tuned-{way}.npy", seen[way][: len(rows)].astype(np.float16))
        np.save(folder / f"ways-{way}.npy", seen[way][len(rows) :].astype(np.float16))
        if later:
            np.save(folder / f"later-{way}.npy", unseen.astype(np.float16))
    seen["both"] = unit(seen["photo"] + seen["alone"])
    json.dump(dict(names=[r["name"] for r in rows], ways=ways, later=later, rows=[{k: r.get(k, "") for k in ("label", "view", "world", "who", "trust", "role")} for r in rows]), open(folder / "names.json", "w"))
    for f in ("teach", "outlines", "grounds"):
        (folder / f"{f}.csv").unlink()
    try:
        scored(settings, folder, rows, {k: v[: len(rows)] for k, v in seen.items()}, {k: v[len(rows) :] for k, v in seen.items()})
        say("DONE", name, dict(Counter(r["role"] for r in rows)))
    except Exception as e:  # the vectors are safe and can be named elsewhere
        say("FAILED", name, "while it was scored", repr(e)[:300])
shutil.rmtree(work / "code")
