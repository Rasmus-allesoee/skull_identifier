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
from skullbench import wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402

images = str(nearby("/kaggle/input", "/tmp/photos"))
where = index(images)
rows = [r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/teach.csv", recursive=True)[0])) if r["name"] in where]
without = SETTINGS.get("without", [])
rows = [r for r, k in zip(rows, wide.share(rows, 10**6, without), strict=True) if k]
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
    fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some])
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
