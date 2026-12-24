"""Go only part of the way from the original encoder to the tuned one, and describe the same photographs again.

Halfway weights often do better on photographs unlike the ones that were taught, and rare species are exactly that.
"""

import csv
import glob
import json
import os
import subprocess
import time

import numpy as np

subprocess.run("pip install -q open_clip_torch", shell=True, check=True)
from skullbench import gpu, wide  # noqa: E402
from skullbench.photos import index, nearby  # noqa: E402
from skullbench.tune import tuned  # noqa: E402
from skullid.species import SPECIES  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
find = lambda name: glob.glob(f"/kaggle/input/**/{name}", recursive=True)[0]  # noqa: E731
where = index(nearby("/kaggle/input", "/tmp/photos"))
known = {r["name"]: r for r in csv.DictReader(open(find("teach.csv")))}
names, later = json.load(open(find("names.json"))), json.load(open(find("later.json")))
rows = [known[n] for n in names]
column = lambda k: np.array([r[k] for r in rows])  # noqa: E731
label, view, world, role = map(column, ("label", "view", "world", "role"))
trust, listed = column("trust").astype(float), sorted(SPECIES)
families = {r["label"]: r["family"] for r in rows}
check, some = (role == "check") & np.isin(label, listed) & (world == "finds"), role == "teach"
json.dump(names, open("/kaggle/working/names.json", "w"))
json.dump(later, open("/kaggle/working/later.json", "w"))
print(len(names), len(later), round(time.time() - start), "s", flush=True)


def described(visual, wanted):
    """Whole crop and two close-ups, weighted as in the identifier."""
    x = gpu.embed(SETTINGS["encoder"], visual, [where[n] for n in wanted], SETTINGS["size"], gpu.three, SETTINGS["embed"], say=200)
    x = x.astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * x[:, 1:].sum(1)
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)


for amount in SETTINGS["amounts"]:
    visual = tuned(gpu.visual(SETTINGS["encoder"], SETTINGS["size"]), find("tuned.pt"), amount)
    x = described(visual, names)
    np.save(f"/kaggle/working/tuned-{amount}.npy", x.astype(np.float16))
    np.save(f"/kaggle/working/tuned-{amount}-later.npy", described(visual, later).astype(np.float16))
    fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some])
    inside, _ = wide.named(fitted, wide.scores(fitted, x[check]), listed)
    guess = np.array(listed)[inside.argmax(1)]
    row = dict(amount=amount, **wide.tally(label[check], view[check], guess, families))
    row["every species"] = float(np.mean([(guess == label[check])[label[check] == k].mean() for k in np.unique(label[check])]))
    print("SCORE", json.dumps({k: round(v, 4) for k, v in row.items()}), round(time.time() - start), "s", flush=True)
