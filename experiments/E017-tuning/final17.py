"""From the vectors of one run to a model that the identifier reads, with its confidence set on development skulls.

final17.py FOLDER VECTORS [--write ARM]. Fits without the development finders and names them with the shipped code. Three numbers
are set there, how sharply similarities count, how much a second photograph adds and when another mammal is the answer.
--write stores them under the name of the arm in frozen.json. Needs torch.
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
RECIPE = dict(shrinkage=0.6, finds=0.5, pull=wide.PULL, sharp=16.0, most=200)
SHARP = (12, 16, 20, 24, 28, 32, 40, 48, 56, 64, 80)
AGREE = (0.0, 0.25, 0.5, 0.75, 1.0)
COST = 0.1  # share of listed development finds that may be called another mammal


def run(folder, stem):
    """(rows of the teaching table, their vectors), for photographs that are still in the table."""
    known = {r["name"]: r for r in rows(TABLE)}
    names = json.loads((Path(folder) / "names.json").read_text())
    there = [i for i, n in enumerate(names) if n in known]
    return [known[names[i]] for i in there], np.load(Path(folder) / f"{stem}.npy")[there].astype(np.float32)


def fitted(table, x, use, recipe=RECIPE):
    """The recipe on the chosen rows, as the arrays that skullid.identify stores."""
    column = lambda k: np.array([r[k] for r, u in zip(table, use, strict=True) if u])  # noqa: E731
    made = wide.fit(
        x[use], column("label"), column("view"), column("world"), column("trust").astype(float),
        recipe["shrinkage"], recipe["pull"], recipe["finds"], recipe["sharp"],
    )  # fmt: skip
    keys = made["keys"]
    out = dict(centre=made["style"][0], matrix=made["style"][1], directions=made["directions"], offsets=made["offsets"])
    out = {k: v.cpu().numpy() for k, v in out.items()}
    return out | dict(names=np.array([k for k, _ in keys]), sides=np.array([s for _, s in keys]), blend=recipe["sharp"])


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
    teach = wide.share(table, RECIPE["most"]) & np.array([r["role"] == "teach" for r in table])
    model = fitted(table, x, teach)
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
        keep = RECIPE | dict(folder=folder, vectors=stem, sharpness=sharp, agreement=agree, margin=round(margin, 5))
        held = json.loads(FROZEN.read_text()) if FROZEN.exists() else {}
        held[sys.argv[sys.argv.index("--write") + 1]] = keep
        FROZEN.write_text(json.dumps(held, indent=1) + "\n")
        print("wrote", FROZEN)
