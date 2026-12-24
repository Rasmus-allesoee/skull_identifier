"""Tune one encoder with or without pasted museum skulls, and score it on the finds of every spent test.

away names species whose finds do not teach. pasted says how many pictures of each museum skull join the teachers as if they were
finds. moved adds other finders' skulls that were cut out and pasted the same way, so that a pasted look stands for no species. It says
how large a share of a species' finds they make up while the encoder learns. The naming layer never sees them. Everything else is as in E017.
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

import numpy as np

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
from skullbench import wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402

images = str(nearby("/kaggle/input", "/tmp/photos"))
where = index(images)
rows = [r for r in csv.DictReader(open(glob.glob(f"/kaggle/input/**/{SETTINGS['rows']}", recursive=True)[0])) if r["name"] in where]
for a, b in SETTINGS.get("same", {}).items():
    rows = [r | dict(label=b) if r["label"] == a else r for r in rows]
rows = [r for r in rows if not (r["role"] == "teach" and r["world"] == "finds" and r["label"] in SETTINGS.get("away", []))]
finds = Counter(r["label"] for r in rows if r["role"] == "teach" and r["world"] == "finds")
teach = {r["name"] for r in rows if r["role"] == "teach"}
pasted = []
for f in sorted(glob.glob("/kaggle/input/**/pasted-*.csv", recursive=True)) if SETTINGS.get("pasted") else []:
    for r in csv.DictReader(open(f)):
        turn = int(r["name"].rsplit("-", 1)[1].split(".")[0])
        if turn < SETTINGS["pasted"] and r["of"] in teach and r["name"] in where and finds[r["label"]] < SETTINGS["enough"]:
            pasted.append(dict(rows[0]) | {k: r[k] for k in ("name", "label", "genus", "family", "view")} | dict(world="finds", who=r["of"], trust=SETTINGS["trust"], role="teach", reviewed="0"))
total = Counter()
for r in rows:
    total[r["label"]] += float(r["trust"]) * (r["role"] == "teach" and r["world"] == "finds")
moved = [r for f in glob.glob("/kaggle/input/**/moved-*.csv", recursive=True) for r in csv.DictReader(open(f))] if SETTINGS.get("moved") else []
moved = [r for r in moved if r["of"] in teach and r["name"] in where]
many, share = Counter(r["label"] for r in moved), SETTINGS.get("moved", 0)
moved = [
    dict(rows[0])
    | {k: r[k] for k in ("name", "label", "genus", "family", "view")}
    | dict(world="finds", who=r["of"], trust=round(total[r["label"]] * share / (1 - share) / many[r["label"]], 4), role="teach", reviewed="0")
    for r in moved
]
print(len(moved), "moved finds of", len(many), "species", flush=True)
rows += pasted + moved
print(len(rows), "rows", len(pasted), "of them pasted", Counter(r["label"] for r in pasted).most_common(20), flush=True)
table = "/kaggle/working/teach.csv"
# Once the settings are frozen, development finders teach as well. They stay in the check, which then only shows that the run is sound.
also = [r | dict(role="teach") for r in rows if r["role"] == "check"] if SETTINGS.get("everyone") else []
with open(table, "w") as f:
    out = csv.DictWriter(f, list(rows[0]))
    out.writeheader()
    out.writerows(rows + also)
print("copied", round(time.time() - start), "s", flush=True)
settings = SETTINGS | dict(table=table, images=images, out="/kaggle/working")
json.dump(settings, open("/kaggle/working/settings.json", "w"))
cards = int(subprocess.check_output("nvidia-smi -L | wc -l", shell=True))
command = ["torchrun", f"--nproc_per_node={cards}", "-m", "skullbench.tune", "/kaggle/working/settings.json"]
here = os.environ | dict(PYTHONPATH="/kaggle/working/code", OMP_NUM_THREADS="1")
with subprocess.Popen(command, env=here, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as run:
    for line in run.stdout:
        print(line, end="", flush=True)
if run.returncode:
    sys.exit("Tuning failed")

from skullbench import gpu  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

names = sorted(SPECIES)
families = {r["label"]: r["family"] for r in rows}
# A share of the teaching photographs is enough to compare settings.
rows = [r for r in rows if not r["name"].startswith("moved/")]
rows = [r for r, k in zip(rows, wide.share(rows, SETTINGS["most"]), strict=True) if k]
column = lambda k: np.array([r[k] for r in rows])  # noqa: E731
label, view, world, role = map(column, ("label", "view", "world", "role"))
trust = column("trust").astype(float)
check = (role == "check") & np.isin(label, names) & (world == "finds")
strangers = (role == "check") & ~np.isin(label, names)
json.dump([r["name"] for r in rows], open("/kaggle/working/names.json", "w"))
print(len(rows), "photographs to score", round(time.time() - start), "s", flush=True)
# Locked photographs are only described here. They are scored once, later, on the machine that knows their names.
later = sorted(n for n in where if n.split("/")[0] in SETTINGS.get("later", []))
json.dump(later, open("/kaggle/working/later.json", "w"))


def described(visual, names):
    """Whole crop and two close-ups, weighted as in the identifier."""
    x = gpu.embed(SETTINGS["encoder"], visual, [where[n] for n in names], SETTINGS["size"], gpu.three, SETTINGS.get("embed", 32), say=100)
    x = x.astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)


out = []
for amount in SETTINGS["amounts"]:
    visual = tuned(gpu.visual(SETTINGS["encoder"], SETTINGS["size"]), "/kaggle/working/tuned.pt", amount)
    x = described(visual, [r["name"] for r in rows])
    np.save(f"/kaggle/working/tuned-{amount}.npy", x.astype(np.float16))
    if later:
        np.save(f"/kaggle/working/tuned-{amount}-later.npy", described(visual, later).astype(np.float16))
    some = role == "teach"
    fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some], **SETTINGS.get("fit", {}))
    found, other = wide.named(fitted, wide.scores(fitted, x[check]), names)
    guess = np.array(names)[found.argmax(1)]
    theirs, off = wide.named(fitted, wide.scores(fitted, x[strangers]), names)
    row = dict(amount=amount, **wide.tally(label[check], view[check], guess, families))
    row |= wide.refusal(found, other, theirs, off)
    out.append(row)
    print("SCORE", json.dumps({k: round(v, 4) for k, v in row.items()}), round(time.time() - start), "s", flush=True)
    everyone = np.flatnonzero(role == "check")
    inside, outside = wide.named(fitted, wide.scores(fitted, x[everyone]), names)
    np.savez(f"/kaggle/working/check-{amount}.npz", rows=everyone, inside=inside, outside=outside)
json.dump(out, open("/kaggle/working/scores.json", "w"), indent=1)
shutil.rmtree("/kaggle/working/code")
