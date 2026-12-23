"""Tune one encoder and score it with the recipe of E016, at several shares of the way from the original."""

import csv
import glob
import json
import os
import shutil
import subprocess
import sys
import time

import numpy as np

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
table = glob.glob("/kaggle/input/**/teach.csv", recursive=True)[0]
settings = SETTINGS | dict(table=table, images="/kaggle/input", out="/kaggle/working")
json.dump(settings, open("/kaggle/working/settings.json", "w"))
cards = int(subprocess.check_output("nvidia-smi -L | wc -l", shell=True))
command = ["torchrun", f"--nproc_per_node={cards}", "-m", "skullbench.tune", "/kaggle/working/settings.json"]
here = os.environ | dict(PYTHONPATH="/kaggle/working/code", OMP_NUM_THREADS="1")
with subprocess.Popen(command, env=here, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as run:
    for line in run.stdout:
        print(line, end="", flush=True)
if run.returncode:
    sys.exit("Tuning failed")

from skullbench import gpu, wide  # noqa: E402
from skullbench.photos import index  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

where = index("/kaggle/input")
rows = [r for r in csv.DictReader(open(table)) if r["name"] in where]
names = sorted(SPECIES)
families = {r["label"]: r["family"] for r in rows}
rng = np.random.default_rng(0)
count = {}
order = rng.permutation(len(rows))
keep = np.zeros(len(rows), bool)
for i in order:  # a share of the teaching photographs is enough to compare settings
    r = rows[i]
    k = r["label"], r["view"], r["world"], r["role"]
    count[k] = count.get(k, 0) + 1
    keep[i] = r["role"] != "teach" or count[k] <= SETTINGS["most"]
rows = [r for r, k in zip(rows, keep, strict=True) if k]
column = lambda k: np.array([r[k] for r in rows])  # noqa: E731
label, view, world, role = map(column, ("label", "view", "world", "role"))
trust = column("trust").astype(float)
check = (role == "check") & np.isin(label, names) & (world == "finds")
strangers = (role == "check") & ~np.isin(label, names)
json.dump([r["name"] for r in rows], open("/kaggle/working/names.json", "w"))
print(len(rows), "photographs to score", round(time.time() - start), "s", flush=True)
out = []
for amount in SETTINGS["amounts"]:
    visual = tuned(gpu.visual(SETTINGS["encoder"], SETTINGS["size"]), "/kaggle/working/tuned.pt", amount)
    x = gpu.embed(SETTINGS["encoder"], visual, [where[r["name"]] for r in rows], SETTINGS["size"], gpu.three, 32, say=100)
    x = x.astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    np.save(f"/kaggle/working/tuned-{amount}.npy", x.astype(np.float16))
    some = role == "teach"
    fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some])
    found, other = wide.named(fitted, wide.scores(fitted, x[check]), names)
    guess = np.array(names)[found.argmax(1)]
    theirs, off = wide.named(fitted, wide.scores(fitted, x[strangers]), names)
    row = dict(amount=amount, **wide.tally(label[check], view[check], guess, families))
    row |= wide.refusal(found, other, theirs, off)
    out.append(row)
    print("SCORE", json.dumps({k: round(v, 4) for k, v in row.items()}), round(time.time() - start), "s", flush=True)
    np.savez(f"/kaggle/working/check-{amount}.npz", found=found, other=other, theirs=theirs, off=off)
json.dump(out, open("/kaggle/working/scores.json", "w"), indent=1)
shutil.rmtree("/kaggle/working/code")
