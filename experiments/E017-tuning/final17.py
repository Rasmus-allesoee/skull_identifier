"""From the vectors of one run to a model that the identifier reads, with its confidence set on development skulls.

final17.py FOLDER VECTORS [--write ARM [FINAL]]. Names the development finders with the shipped code and a model that never saw them. Three numbers
are set there, how sharply similarities count, how much a second photograph adds and when another mammal is the answer.
--write stores them under the name of the arm in frozen.json. FINAL is the run that takes the test, when the same settings have
taught an encoder once more with the development finders included. The models come from the fit jobs on Kaggle.
"""

import json
import sys
import time
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np
from leads17 import OUT
from places17 import shared
from teach17 import TABLE

from skullbench import wide
from skullbench.common import rows
from skullid.evidence import OTHER, posterior
from skullid.identify import by_name
from skullid.species import SPECIES, family

FROZEN = Path(__file__).resolve().parent / "frozen.json"
JOBS = FROZEN.parent / "kaggle/jobs.json"
SHARP = (12, 16, 20, 24, 28, 32, 40, 48, 56, 64, 80)
AGREE = (0.0, 0.25, 0.5, 0.75, 1.0)
COST = 0.1  # share of listed development finds that may be called another mammal


def run(folder, stem):
    """(rows of the teaching table, their vectors), for photographs that are still in the table."""
    known = {r["name"]: r for r in rows(TABLE)}
    names = json.loads((Path(folder) / "names.json").read_text())
    there = [i for i, n in enumerate(names) if n in known]
    return [known[names[i]] for i in there], np.load(Path(folder) / f"{stem}.npy")[there].astype(np.float32)


def recipe(folder, stem):
    """How the fit job on Kaggle made the model of this run."""
    jobs = [j["settings"] for j in json.loads(JOBS.read_text()).values() if j.get("script") == "fit.py"]
    mine = next(s for s in jobs if [Path(folder).name, stem] in s["runs"])
    how = dict(shrinkage=0.6, finds=wide.FINDS, pull=wide.PULL, sharp=mine["sharp"], most=mine["most"])
    return how | dict(unchecked_left_out=mine.get("without", []))


def ready(folder, stem, which):
    """The model that a fit job on Kaggle brought back. held never saw the development finders, full did."""
    with np.load(Path("runs/E017/models") / f"{Path(folder).name}-{stem}-{which}.npz") as stored:
        return {k: stored[k] for k in stored}


def outside(model):
    return sorted(set(model["names"].tolist()) - set(SPECIES))


def similar(model, x):
    """Similarity per name and photograph, by the code that ships."""
    how = dict(sharpness=model["blend"], outside=outside(model))
    return [by_name(model, how, v)[0] for v in x]


def joined(found, some):
    return {k: float(np.mean([found[i][k] for i in some])) for k in found[0]}


def loss(cases, sharp):
    """Mean surprise at the right name, listed names only. cases holds (similarities, truth, photographs)."""
    out = []
    for s, truth, _ in cases:
        p = posterior({k: v for k, v in s.items() if k != OTHER}, sharp)
        out.append(-np.log(max(p[truth], 1e-9)))
    return float(np.mean(out))


def pairs(table):
    """Two photographs of one skull from different sides."""
    skull = {f"{r['set']}/{r['key']}.jpg": r["skull"] for r in rows(OUT / "upload/bank/bank.csv")}
    groups = defaultdict(list)
    for i, r in enumerate(table):
        groups[skull.get(r["name"], r["name"])].append(i)
    return [(a, b) for some in groups.values() for a, b in combinations(some, 2) if table[a]["view"] != table[b]["view"]]


if __name__ == "__main__":
    folder, stem = sys.argv[1:3]
    start = time.time()
    table, x = run(folder, stem)
    model = ready(folder, stem, "held")
    twice = shared()
    check = [i for i, r in enumerate(table) if r["role"] == "check" and r["name"] not in twice]
    mine, found = [table[i] for i in check], similar(model, x[check])
    listed = [i for i, r in enumerate(mine) if r["label"] in SPECIES and r["world"] == "finds"]
    away = [i for i, r in enumerate(mine) if r["label"] not in SPECIES]
    best = lambda s: max((v, k) for k, v in s.items() if k != OTHER)[1]  # noqa: E731
    column = lambda k: [mine[i][k] for i in listed]  # noqa: E731
    families = {k: family(k) for k in SPECIES}
    score = wide.tally(column("label"), column("view"), [best(found[i]) for i in listed], families)
    print({k: round(v, 4) for k, v in score.items()}, round(time.time() - start), "s")

    one = [(found[i], mine[i]["label"], 1) for i in listed]
    sharp = min(SHARP, key=lambda s: loss(one, s))
    print("sharpness", {s: round(loss(one, s), 3) for s in SHARP}, "taken", sharp)
    two = [(joined(found, p), mine[p[0]]["label"], 2) for p in pairs(mine) if mine[p[0]]["label"] in SPECIES]
    agree = min(AGREE, key=lambda a: loss(two, sharp * 2**a))
    print(len(two), "pairs right together", sum(best(s) == t for s, t, _ in two), "agreement", {a: round(loss(two, sharp * 2**a), 3) for a in AGREE}, "taken", agree)
    lead = lambda s: s[OTHER] - max(v for k, v in s.items() if k != OTHER)  # noqa: E731
    margin = -float(np.quantile([lead(found[i]) for i in listed], 1 - COST))
    turned = sum(lead(found[i]) + margin > 0 for i in listed)
    refused = sum(lead(found[i]) + margin > 0 for i in away)
    print("margin", round(margin, 4), "turns away", turned, "of", len(listed), "and refuses", refused, "of", len(away))
    shares = []
    for s, truth, _ in one:
        p = posterior({k: v for k, v in s.items() if k != OTHER}, sharp)
        top = max(p, key=p.get)
        shares.append((p[top], top == truth))
    for low, high in ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 0.98), (0.98, 1.01)):
        some = [h for p, h in shares if low <= p < high]
        if some:
            print(f"stated {low:.2f} to {high:.2f}: {sum(some)}/{len(some)} right")
    if "--write" in sys.argv:
        name, *final = sys.argv[sys.argv.index("--write") + 1 :]
        keep = recipe(folder, stem) | dict(folder=(final or [folder])[0], development=folder, vectors=stem)
        keep |= dict(sharpness=sharp, agreement=agree, margin=round(margin, 5))
        held = json.loads(FROZEN.read_text()) if FROZEN.exists() else {}
        held[name] = keep
        FROZEN.write_text(json.dumps(held, indent=1) + "\n")
        print("wrote", FROZEN)
