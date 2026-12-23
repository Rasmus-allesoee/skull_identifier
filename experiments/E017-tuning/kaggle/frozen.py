"""Vectors of every photograph from encoders as they come, and the recipe of E016 on top.

Compares encoders and sizes on the same development skulls, with reviewed photographs only and with everything.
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
from skullid.species import SPECIES  # noqa: E402

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
rows = list(csv.DictReader(open(glob.glob("/kaggle/input/**/teach.csv", recursive=True)[0])))
where = index(nearby("/kaggle/input", "/tmp/photos"))
missing = [r["name"] for r in rows if r["name"] not in where]
rows = [r for r in rows if r["name"] in where]
print(len(rows), "photographs", len(missing), "missing", missing[:3], round(time.time() - start), "s", flush=True)
families = {r["label"]: r["family"] for r in rows}
column = lambda k: np.array([r[k] for r in rows])  # noqa: E731
label, view, world, role, seen = map(column, ("label", "view", "world", "role", "reviewed"))
trust = column("trust").astype(float)
names = sorted(SPECIES)
# Locked photographs are described here and scored later, on the machine that knows their names.
later = sorted(n for n in where if n.split("/")[0] in SETTINGS.get("later", []))
json.dump(later, open("/kaggle/working/later.json", "w"))
WAYS = dict(reviewed=["finds", "naturalis", "museums"], finds=["naturalis"], everything=[])
ways = {w: wide.share(rows, SETTINGS.get("most", 10**6), out) & (role == "teach") for w, out in WAYS.items()}
check = (role == "check") & np.isin(label, names) & (world == "finds")
strangers = (role == "check") & ~np.isin(label, names)
with open("/kaggle/working/names.json", "w") as f:
    json.dump([r["name"] for r in rows], f)


def joined(x):
    """Whole crop and two close-ups, weighted as in the identifier."""
    x = x.astype(np.float32)
    x /= np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)
    x = x[:, 0] + 0.5 * (x[:, 1:].sum(1) if x.shape[1] > 1 else 0)
    return x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)


table = []
for name, size in SETTINGS["encoders"]:
    x = joined(gpu.embed(name, gpu.visual(name, size), [where[r["name"]] for r in rows], size, gpu.three, SETTINGS["batch"], say=100))
    np.save(f"/kaggle/working/{name}-{size}.npy", x.astype(np.float16))
    if later:
        y = joined(gpu.embed(name, gpu.visual(name, size), [where[n] for n in later], size, gpu.three, SETTINGS["batch"], say=100))
        np.save(f"/kaggle/working/{name}-{size}-later.npy", y.astype(np.float16))
    for teaches, some in ways.items():
        if teaches == "everything" and (seen == "1").all():
            continue
        fitted = wide.fit(x[some], label[some], view[some], world[some], trust[some])
        found, other = wide.named(fitted, wide.scores(fitted, x[check]), names)
        guess = np.array(names)[found.argmax(1)]
        row = dict(encoder=name, size=size, teaches=teaches, n=int(some.sum()), **wide.tally(label[check], view[check], guess, families))
        theirs, off = wide.named(fitted, wide.scores(fitted, x[strangers]), names)
        row |= wide.refusal(found, other, theirs, off)
        table.append(row)
        print(json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}), round(time.time() - start), "s", flush=True)
        everyone = np.flatnonzero(role == "check")
        inside, outside = wide.named(fitted, wide.scores(fitted, x[everyone]), names)
        np.savez(f"/kaggle/working/check-{name}-{size}-{teaches}.npz", rows=everyone, inside=inside, outside=outside)
json.dump(table, open("/kaggle/working/frozen.json", "w"), indent=1)
