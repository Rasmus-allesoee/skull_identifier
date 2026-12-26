"""Learn only the naming step again, on the vectors a finished run left behind. No graphics card needed.

Every arm changes one thing. same counts one species as another, drop leaves species out, fit changes the recipe, erase takes out the directions in which finds and
museum photographs of one class differ, and join puts both ways of looking side by side instead of adding them up. align moves every museum vector to where the finds are, by the
mean of the two worlds or by their spread as well, both measured on classes that have finds and museum photographs. Pasted pictures never teach.
"""

import glob
import json
import os
import time

import numpy as np

from skullbench import wide
from skullid.species import SPECIES, family

SETTINGS = json.loads(os.environ["JOB"])
start = time.time()
say = lambda *a: print(round(time.time() - start), "s", *a, flush=True)  # noqa: E731
unit = lambda x: x / np.linalg.norm(x, axis=-1, keepdims=True).clip(1e-6)  # noqa: E731
names, families = sorted(SPECIES), {k: family(k) for k in SPECIES}
home = next(os.path.dirname(p) for p in glob.glob("/kaggle/input/**/names.json", recursive=True) if f"/skull-{SETTINGS['run']}/" in p)
rows = json.load(open(f"{home}/names.json"))["rows"]
x = {w: np.load(f"{home}/tuned-{w}.npy").astype(np.float32) for w in ("photo", "alone")}
label, view, world, role = (np.array([r[k] for r in rows]) for k in ("label", "view", "world", "role"))
trust = np.array([float(r["trust"] or 0) for r in rows])
teach, check = role == "teach", (role == "check") & np.isin(label, names) & (world == "finds")
strangers = (role == "check") & ~np.isin(label, names)
few = np.isin(label[check], SETTINGS["scarce"])


def erased(z, own, much):
    """Vectors without the main directions between the finds and the museum photographs of a class."""
    kinds, gaps = world[teach] == "finds", []
    for key in sorted(set(zip(own, view[teach], strict=True))):
        here = (own == key[0]) & (view[teach] == key[1])
        a, b = here & kinds, here & ~kinds
        if min(a.sum(), b.sum()) >= 5:
            gaps.append((z[teach][a].mean(0) - z[teach][b].mean(0)) * np.sqrt(min(a.sum(), b.sum(), 50)))
    axes = np.linalg.svd(np.array(gaps), full_matrices=False)[2][:much]
    return unit(z - z @ axes.T @ axes), len(gaps)


def aligned(z, own, how, shrinkage=0.3):
    """Museum vectors moved to the finds. Every class with both kinds counts the same."""
    kinds, gaps, spread = world[teach] == "finds", [], {True: [], False: []}
    for key in sorted(set(zip(own, view[teach], strict=True))):
        here = (own == key[0]) & (view[teach] == key[1])
        if min((here & kinds).sum(), (here & ~kinds).sum()) < 5:
            continue
        means = {k: z[teach][here & (kinds == k)].mean(0) for k in (True, False)}
        gaps.append((means[True], means[False]))
        for k in (True, False):
            some = z[teach][here & (kinds == k)]
            spread[k].append((some - means[k])[:200].T @ (some - means[k])[:200] / (min(len(some), 200) - 1))
    there, here = np.mean([g[0] for g in gaps], 0), np.mean([g[1] for g in gaps], 0)
    move = np.eye(z.shape[1])
    if how == "spread":
        root = {}
        for k, power in ((False, -0.5), (True, 0.5)):
            c = np.mean(spread[k], 0)
            c = (1 - shrinkage) * c + shrinkage * np.trace(c) / len(c) * np.eye(len(c))
            values, axes = np.linalg.eigh(c)
            root[k] = (axes * values**power) @ axes.T
        move = root[False] @ root[True]
    out, museum = z.copy(), world != "finds"
    out[museum] = (z[museum] - here) @ move + there
    return unit(out.astype(np.float32)), len(gaps)


THREE = ("Vulpes vulpes", "Meles meles", "Martes foina")
out = []
for name, arm in SETTINGS["arms"].items():
    own = np.array([arm.get("same", {}).get(k, k) for k in label[teach]])
    a, b = arm.get("weights", [1, 1])
    z = unit(np.concatenate([a * x["photo"], b * x["alone"]], 1)) if arm.get("join") else unit(a * x["photo"] + b * x["alone"])
    if arm.get("erase"):
        z, many = erased(z, own, arm["erase"])
        say(name, many, "classes have both kinds")
    if arm.get("align"):
        z, many = aligned(z, own, arm["align"])
        say(name, many, "classes have both kinds")
    keep = ~np.isin(own, arm.get("drop", []))
    fitted = wide.fit(z[teach][keep], own[keep], view[teach][keep], world[teach][keep], trust[teach][keep], **(dict(prior=1.0) | arm.get("fit", {})))
    found, other = wide.named(fitted, wide.scores(fitted, z[check]), names)
    guess = np.array(names)[found.argmax(1)]
    row = dict(arm=name, **wide.tally(label[check], view[check], guess, families), scarce=int((guess == label[check])[few].sum()), three=int((guess == label[check])[np.isin(label[check], THREE)].sum()))
    kin = np.isin(label[strangers], list(arm.get("same", {})))
    theirs, off = wide.named(fitted, wide.scores(fitted, z[strangers]), names)
    row |= wide.refusal(found, other, theirs[~kin], off[~kin]) | dict(kin=int(kin.sum()))
    say("ARM", json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in row.items()}))
    row["each"] = {k: [int((guess[label[check] == k] == k).sum()), int((label[check] == k).sum()), int((guess[label[check] != k] == k).sum())] for k in names}
    say({k.split()[0][:2] + "." + k.split()[1][:5]: "/".join(map(str, v)) for k, v in row["each"].items()})
    out.append(row)
    np.save(f"/kaggle/working/found-{name}.npy", found.astype(np.float32))
json.dump(out, open("/kaggle/working/arms.json", "w"), indent=1)
