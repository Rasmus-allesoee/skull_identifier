"""Do museum skulls of the look-alikes help, and does a second step that only knows one family?

Works on vectors that earlier jobs left behind. The first fit names family and species as always. The second is fitted on one family alone, so what it
calls style and what it calls difference are those of that family, and it orders the listed species of the family that the first one chose.
"""

import csv
import glob
import json
import os
import time

import numpy as np

from skullbench import wide
from skullid.species import SPECIES

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
NAMES, SIDES = sorted(SPECIES), ("below", "above", "side")
SCARCE = SETTINGS["scarce"]
table = {r["name"]: r for r in csv.DictReader(open(glob.glob("/kaggle/input/**/full.csv", recursive=True)[0]))}
made = {r["name"]: r for f in glob.glob("/kaggle/input/**/pasted-*.csv", recursive=True) for r in csv.DictReader(open(f))}
kin = {r["label"]: r["family"] for r in table.values()}
where, parts = {}, []
for names, file in SETTINGS["vectors"]:
    some = json.load(open(glob.glob(f"/kaggle/input/**/{names}", recursive=True)[0]))
    x = np.load(glob.glob(f"/kaggle/input/**/{file}", recursive=True)[0]).astype(np.float32)
    for i, n in enumerate(some):
        if n not in where and (n in table or n in made):
            where[n] = len(parts)
            parts.append(x[i])
names, x = list(where), np.array(parts)
x /= np.linalg.norm(x, axis=1, keepdims=True).clip(1e-6)
rows = [table.get(n) or dict(made[n], world="finds", trust="0.3", role="pasted") for n in names]
label, view, world, role, family = (np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role", "family"))
trust, fresh = np.array([float(r["trust"]) for r in rows]), np.array([n.startswith("fresh/") for n in names])
turn = np.array([int(n.rsplit("-", 1)[1][0]) if n in made else 99 for n in names])
check = (role == "check") & (world == "finds") & np.isin(label, NAMES)
others = (role == "check") & ~np.isin(label, NAMES)
print(len(names), "rows", int(fresh.sum()), "fresh", int(check.sum()), "to name", round(time.time() - start), "s", flush=True)
truth, side, home = label[check], view[check], np.array([kin[k] for k in NAMES])
out = []
for arm in SETTINGS["arms"]:
    use = (role == "teach") & wide.share(rows, SETTINGS["most"])
    if not arm.get("fresh"):
        use &= ~fresh
    if arm.get("without"):  # an old look that stands for a few names steps back
        use &= ~(np.isin(label, arm["without"]) & (world != "finds"))
    count = {k: int(((label == k) & use & (world == "finds")).sum()) for k in NAMES}
    extra = (role == "pasted") & (turn < arm.get("pasted", 0)) & np.array([count.get(k, 0) < 60 for k in label])
    first = use | extra if arm.get("pasted_first") else use
    how = arm.get("fit", {})
    fitted = wide.fit(x[first], label[first], view[first], world[first], trust[first], **how)
    found, other = wide.named(fitted, wide.scores(fitted, x[check]), NAMES)
    theirs, off = wide.named(fitted, wide.scores(fitted, x[others]), NAMES)
    guess = found.argmax(1)
    if arm.get("expert"):
        odds = np.exp(16 * (found - found.max(1, keepdims=True)))
        total = np.stack([odds[:, home == f].sum(1) for f in np.unique(home)], 1)
        chosen = np.unique(home)[total.argmax(1)]
        second = use | extra
        for f in np.unique(home):
            mine, here = second & (family == f), chosen == f
            listed = np.flatnonzero(home == f)
            if len(listed) < 2 or not here.any():
                continue
            model = wide.fit(x[mine], label[mine], view[mine], world[mine], trust[mine], **(how | arm.get("expert_fit", {})))
            again, _ = wide.named(model, wide.scores(model, x[check][here]), [NAMES[i] for i in listed])
            share = arm["expert"]
            guess[here] = listed[(share * again + (1 - share) * found[here][:, listed]).argmax(1)]
    guess = np.array(NAMES)[guess]
    row = dict(arm=arm["name"], **wide.tally(truth, side, guess, kin), **wide.refusal(found, other, theirs, off))
    row["each"] = {k: [int((guess[truth == k] == k).sum()), int((truth == k).sum()), int((guess[truth != k] == k).sum())] for k in NAMES if (truth == k).any()}
    cells = [np.mean(guess[(truth == k) & (side == v)] == k) for v in SIDES for k in NAMES if k not in SCARCE and ((truth == k) & (side == v)).sum() >= 5]
    row["others"], row["scarce"] = float(np.mean(cells)), sum(row["each"][k][0] for k in SCARCE)
    np.savez(f"/kaggle/working/guess-{len(out):02}.npz", guess=guess, truth=truth, view=side, name=np.array(names)[check])
    out.append(row)
    print(f"{arm['name']:32} mean {row['mean']:.3f} others {row['others']:.3f} scarce {row['scarce']}/{sum(row['each'][k][1] for k in SCARCE)} right {row['right']} refused {row['refused']:.3f}",
          {k.split()[0][:2] + "." + k.split()[1][:5]: "/".join(map(str, row["each"][k])) for k in SETTINGS["watch"]}, round(time.time() - start), "s", flush=True)
json.dump(out, open("/kaggle/working/family.json", "w"), indent=1)
