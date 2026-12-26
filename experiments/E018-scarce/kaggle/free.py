"""Tune an encoder that cannot lean on the ground, then describe every photograph as it is and as a skull alone.

The outlines and empty grounds of outline.py let the training lay a skull on another ground each time it is drawn. mix says how often a find and a
museum skull keep their own ground, lie on an even one or on that of another finder. A photograph competes only with
species that its own kind has. Scores follow for three ways of looking, the photograph, the skull alone and both together, on the
finds of every spent test. The ground test of 24 December is repeated on the same pictures. With average, nothing is trained and the mean
of the weights of earlier runs is described instead. With everyone, the development finds teach too and the scores mean nothing.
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

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
from skullbench import ground, wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402

say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
images = str(nearby("/kaggle/input", "/tmp/photos"))
where = index(images)
rows = [r for r in csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['rows']}", recursive=True)[0])) if r["name"] in where]
for a, b in SETTINGS.get("same", {}).items():
    there = next(r for r in rows if r["label"] == b)
    rows = [r | {k: there[k] for k in ("label", "genus", "family")} if r["label"] == a else r for r in rows]
away = SETTINGS.get("away", [])
rows = [r for r in rows if not (r["role"] == "teach" and r["world"] == "finds" and r["label"] in away)]
if SETTINGS.get("everyone"):  # once the settings are frozen
    rows += [r | dict(role="teach") for r in rows if r["role"] == "check"]
work = Path("/kaggle/working")
with open(work / "teach.csv", "w") as f:
    out = csv.DictWriter(f, list(rows[0]))
    out.writeheader()
    out.writerows(rows)
# The parts of the outline job become one table each.
for kind in ("outline", "ground"):
    parts = [list(csv.DictReader(open(p))) for p in sorted(glob.glob(f"/kaggle/input/**/{kind}-[0-9]*.csv", recursive=True))]
    some = [r for p in parts for r in p]
    if kind == "ground":  # nobody who is tested or left out lends a ground
        teach = {r["name"] for r in rows if r["role"] == "teach"} - {r["name"] for r in rows if r["role"] == "check"}
        some = [r for r in some if r["name"] in teach]
    with open(work / f"{kind}s.csv", "w") as f:
        out = csv.DictWriter(f, list(some[0]))
        out.writeheader()
        out.writerows(some)
    say(len(some), kind)
if SETTINGS.get("average"):  # runs that started from the same encoder can share one set of weights
    import torch

    paths = [next(p for p in glob.glob("/kaggle/input/**/tuned.pt", recursive=True) if f"/skull-{n}/" in p) for n in SETTINGS["average"]]
    held = [torch.load(p, map_location="cpu", weights_only=True) for p in paths]
    if any(set(h) != set(held[0]) for h in held):
        sys.exit("These runs tuned different layers")
    torch.save({k: sum(h[k].float() for h in held) / len(held) for k in held[0]}, work / "tuned.pt")
    say("averaged", paths)
else:
    settings = SETTINGS | dict(table=str(work / "teach.csv"), images=images, outlines=str(work), out=str(work))
    if SETTINGS.get("begin"):  # go on from the weights of an earlier run
        settings["begin"] = next(os.path.dirname(p) for p in glob.glob("/kaggle/input/**/heads.pt", recursive=True) if f"/skull-{SETTINGS['begin']}/" in p)
    json.dump(settings, open(work / "settings.json", "w"))
    cards = int(subprocess.check_output("nvidia-smi -L | wc -l", shell=True))
    command = ["torchrun", f"--nproc_per_node={cards}", "-m", "skullbench.tune", str(work / "settings.json")]
    here = os.environ | dict(PYTHONPATH=str(work / "code"), OMP_NUM_THREADS="1")
    with subprocess.Popen(command, env=here, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as run:
        for line in run.stdout:
            print(line, end="", flush=True)
    if run.returncode:
        sys.exit("Tuning failed")

from skullbench import gpu  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.looks import Look  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

names = sorted(SPECIES)
families = {r["label"]: r["family"] for r in rows}
once = {}
for r in rows:  # a development photograph that also teaches is described once
    once.setdefault(r["name"], r)
rows = list(once.values())
rows = [r for r, k in zip(rows, wide.share(rows, SETTINGS["most"]), strict=True) if k]
# Species that hardly any finder photographed also teach the last step with their museum skulls pasted into finds.
found = Counter(r["label"] for r in rows if r["role"] == "teach" and r["world"] == "finds")
kept = {r["name"]: r for r in rows if r["role"] == "teach" and r["world"] != "finds" and found[r["label"]] < SETTINGS.get("enough", 60)}
pasted = []
for p in sorted(glob.glob("/kaggle/input/**/pasted-[0-9]*.csv", recursive=True)) if SETTINGS.get("pasted") else []:
    for r in csv.DictReader(open(p)):
        if r["of"] in kept and r["name"] in where and int(r["name"].rsplit("-", 1)[1][0]) <= SETTINGS["pasted"] and r["ground"] != "plain":
            pasted.append(kept[r["of"]] | dict(name=r["name"], of=r["of"], world="finds", trust=str(SETTINGS["trust"]), role="pasted"))
rows += pasted
column = lambda k: np.array([r[k] for r in rows])  # noqa: E731
label, view, world, role = map(column, ("label", "view", "world", "role"))
trust = column("trust").astype(float)
check, strangers = (role == "check") & np.isin(label, names) & (world == "finds"), (role == "check") & ~np.isin(label, names)
masks = {r["name"]: where[r["file"]] for r in csv.DictReader(open(work / "outlines.csv")) if ground.usable(r) and r["file"] in where}
later = sorted(n for n in where if n.split("/")[0] in SETTINGS.get("later", []))
ways = sorted(n for n in where if n.split("/")[0] == "ways")
json.dump(dict(names=column("name").tolist(), rows=[{k: r.get(k, "") for k in ("label", "view", "world", "who", "trust", "role", "of")} for r in rows], later=later, ways=ways, alone=[n in masks for n in column("name").tolist() + later]), open(work / "names.json", "w"))
say(len(rows), "photographs to describe,", int(sum(r["name"] in masks for r in rows)), "with an outline", len(later), "locked", len(ways), "ways")
visual = tuned(gpu.visual(SETTINGS["encoder"], SETTINGS["size"]), work / "tuned.pt", 1.0)


def described(some, alone=False):
    """Whole and two close-ups, weighted as in the identifier. alone cuts the skull out first, where its outline is good."""
    places = [(where[n], masks.get(n) if alone else None) for n in some]
    x = gpu.embed(SETTINGS["encoder"], visual, places, SETTINGS["size"], Look(alone=True), SETTINGS.get("embed", 32), say=100).astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)


unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
seen = {}
for way in ("photo", "alone"):
    if way == "photo":
        seen[way] = described(column("name"))
    else:  # a pasted skull alone is the museum skull alone
        real = [r["name"] for r in rows if r["role"] != "pasted"]
        x, at = described(real, True), {n: i for i, n in enumerate(real)}
        seen[way] = x[[at[r.get("of") or r["name"]] for r in rows]]
    np.save(work / f"tuned-{way}.npy", seen[way].astype(np.float16))
    if later:
        np.save(work / f"later-{way}.npy", described(later, way == "alone").astype(np.float16))
    say("described", way)
seen["both"] = unit(seen["photo"] + seen["alone"])
if ways:
    np.save(work / "ways.npy", described(ways).astype(np.float16))
out = []
for way, x in seen.items():
    some = (role == "teach") | ((role == "pasted") & (way != "alone")) | (role == "check" if SETTINGS.get("everyone") else False)
    fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some], **SETTINGS.get("fit", {}))
    species, sides = zip(*fitted["keys"], strict=True)
    arrays = dict(centre=fitted["style"][0], matrix=fitted["style"][1], directions=fitted["directions"], offsets=fitted["offsets"])
    np.savez(work / f"model-{way}.npz", names=np.array(species), sides=np.array(sides), blend=16.0, **{k: v.cpu().numpy() for k, v in arrays.items()})
    found, other = wide.named(fitted, wide.scores(fitted, x[check]), names)
    guess = np.array(names)[found.argmax(1)]
    row = dict(way=way, **wide.tally(label[check], view[check], guess, families))
    if strangers.any():
        row |= wide.refusal(found, other, *wide.named(fitted, wide.scores(fitted, x[strangers]), names))
    row["each"] = {k: [int((guess[label[check] == k] == k).sum()), int((label[check] == k).sum()), int((guess[label[check] != k] == k).sum())] for k in names}
    out.append(row)
    say("SCORE", json.dumps({k: round(v, 4) for k, v in row.items() if isinstance(v, (int, float))} | dict(way=way)))
    say({k.split()[0][:2] + "." + k.split()[1][:5]: "/".join(map(str, v)) for k, v in row["each"].items()})
    if ways and way == "photo":
        y = np.load(work / "ways.npy").astype(np.float32)
        said = np.array(names)[wide.named(fitted, wide.scores(fitted, y), names)[0].argmax(1)]
        truth = {ground.stem(r["name"]): r["label"] for r in rows}
        ok = Counter()
        for n, g in zip(ways, said, strict=True):
            of, kind = n.split("/")[1].rsplit(".", 1)[0].rsplit("-", 1)
            ok[kind] += truth.get(of) == g
        say("WAYS", dict(ok), "of", len(ways) // 5)
json.dump(out, open(work / "scores.json", "w"), indent=1)
shutil.rmtree(work / "code")
