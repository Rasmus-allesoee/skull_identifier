"""Try settings of the naming recipe on vectors that a tuned encoder made. No graphics card is needed.

Every setting changes one thing from the base. Scores come from all development finders and from two halves of them, so a
setting that only fits one half can be seen.
"""

import csv
import glob
import hashlib
import json
import os
import time

import numpy as np

from skullbench import wide
from skullid.species import SPECIES

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
find = lambda name: glob.glob(f"/kaggle/input/**/{name}", recursive=True)[0]  # noqa: E731
known = {r["name"]: r for r in csv.DictReader(open(find("teach.csv")))}
names = json.load(open(find("names.json")))
there = [i for i, n in enumerate(names) if n in known]
rows = [known[names[i]] for i in there]
x = np.load(find("tuned-1.0.npy"))[there].astype(np.float32)
column = lambda k: np.array([r[k] for r in rows])  # noqa: E731
label, view, world, role = map(column, ("label", "view", "world", "role"))
trust, listed = column("trust").astype(float), sorted(SPECIES)
families = {r["label"]: r["family"] for r in rows}
check = (role == "check") & np.isin(label, listed) & (world == "finds")
museum = (role == "check") & np.isin(label, listed) & (world != "finds")
strangers = (role == "check") & ~np.isin(label, listed)
half = np.array([hashlib.sha256(r["who"].encode()).digest()[0] % 2 for r in rows])
base = dict(shrinkage=0.6, finds=0.5, pull=wide.PULL, sharp=16.0, most=200, without=[])
out = []
for change in SETTINGS["changes"]:
    s = base | change
    use = wide.share(rows, s["most"], s["without"]) & (role == "teach")
    wide.MOST = max(0.003, 30 * s["pull"])
    fitted = wide.fit(x[use], label[use], view[use], world[use], trust[use], s["shrinkage"], s["pull"], s["finds"], s["sharp"])
    inside, other = wide.named(fitted, wide.scores(fitted, x), listed)
    guess = np.array(listed)[inside.argmax(1)]
    row = change | dict(n=int(use.sum()), **wide.tally(label[check], view[check], guess[check], families))
    for h in (0, 1):
        some = check & (half == h)
        row[f"half {h}"] = wide.tally(label[some], view[some], guess[some], families)["mean"]
    right = guess == label
    row["every species"] = float(np.mean([right[check & (label == k)].mean() for k in np.unique(label[check])]))
    row["museum"] = float(np.mean([right[museum & (label == k)].mean() for k in np.unique(label[museum])]))
    row["refused"] = wide.refusal(inside[check], other[check], inside[strangers], other[strangers])["refused"]
    out.append(row)
    print(json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}), round(time.time() - start), "s", flush=True)
json.dump(out, open("/kaggle/working/sweep.json", "w"), indent=1)
