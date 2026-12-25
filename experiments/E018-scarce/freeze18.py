"""Set the confidence of one run on development finds and store the way of looking that won. Scores no locked photograph.

freeze18.py RUN [--write WAY FINAL]. RUN is a folder that free.py filled without the development finds. Every way of looking is named with the
shipped code, the photograph, the skull alone and both together. Sharpness, the worth of a second photograph and the margin for another mammal
follow as in E017. --write puts them in frozen.json for the run FINAL, which was taught by everyone with the same settings.
"""

import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "E017-tuning"))
from final17 import AGREE, COST, SHARP, joined, loss, outside, similar  # noqa: E402

from skullbench import sets, wide  # noqa: E402
from skullbench.common import rows  # noqa: E402
from skullid.evidence import OTHER, posterior  # noqa: E402
from skullid.species import SPECIES, family  # noqa: E402

FROZEN = Path(__file__).resolve().parent / "frozen.json"
WAYS = ("photo", "alone", "both")
SCARCE = (
    "Mustela erminea", "Mustela nivalis", "Mustela putorius", "Martes martes", "Sciurus vulgaris", "Talpa europaea", "Erinaceus europaeus",
    "Pipistrellus pipistrellus", "Plecotus auritus", "Myotis mystacinus",
)  # fmt: skip


def vectors(folder, way, which="tuned"):
    """What one way of looking gives. Both is the middle of the photograph and the skull alone."""
    seen = [np.load(Path(folder) / f"{which}-{w}.npy").astype(np.float32) for w in (("photo", "alone") if way == "both" else (way,))]
    x = sum(seen)
    return x / np.linalg.norm(x, axis=1, keepdims=True).clip(1e-6)


def model_of(folder, way):
    with np.load(Path(folder) / f"model-{way}.npz") as stored:
        return {k: stored[k] for k in stored}


def skulls():
    """{photograph: skull} for every set with several photographs of one skull."""
    out = {f"{r['set']}/{r['key']}.jpg": r["skull"] for r in rows("runs/E017/upload/bank/bank.csv")}
    for s in ("tuning-confirmation-v1", "tuning-strangers-v1"):
        out |= {f"{s}/{r['key']}.jpg": f"{s}/{r['key'][:-1]}" for r in sets.records_of(s)}
    return out


def pairs(names, views):
    known, groups = skulls(), defaultdict(list)
    for i, n in enumerate(names):
        groups[known.get(n, n)].append(i)
    return [(a, b) for some in groups.values() for a, b in combinations(some, 2) if views[a] != views[b]]


def best(s):
    return max((v, k) for k, v in s.items() if k != OTHER)[1]


def lead(s):
    return s[OTHER] - max(v for k, v in s.items() if k != OTHER)


def settled(folder, way):
    """(settings, report) of one way of looking on the development finds."""
    held = json.loads((Path(folder) / "names.json").read_text())
    check = [i for i, r in enumerate(held["rows"]) if r["role"] == "check"]
    mine, names = [held["rows"][i] for i in check], [held["names"][i] for i in check]
    found = similar(model_of(folder, way), vectors(folder, way)[check])
    listed = [i for i, r in enumerate(mine) if r["label"] in SPECIES and r["world"] == "finds"]
    away = [i for i, r in enumerate(mine) if r["label"] not in SPECIES]
    column = lambda k: [mine[i][k] for i in listed]  # noqa: E731
    guess = [best(found[i]) for i in listed]
    report = {k: round(v, 4) for k, v in wide.tally(column("label"), column("view"), guess, {k: family(k) for k in SPECIES}).items()}
    scarce = [(t, g) for t, g in zip(column("label"), guess, strict=True) if t in SCARCE]
    one = [(found[i], mine[i]["label"], 1) for i in listed]
    sharp = min(SHARP, key=lambda s: loss(one, s))
    two = [(joined(found, p), mine[p[0]]["label"], 2) for p in pairs(names, [r["view"] for r in mine]) if mine[p[0]]["label"] in SPECIES]
    agree = min(AGREE, key=lambda a: loss(two, sharp * 2**a))
    margin = -float(np.quantile([lead(found[i]) for i in listed], 1 - COST))
    report |= dict(finds=len(listed), scarce=f"{sum(t == g for t, g in scarce)}/{len(scarce)}")
    report |= dict(surprise=round(loss(one, sharp), 4), pairs=f"{sum(best(s) == t for s, t, _ in two)}/{len(two)}")
    report |= dict(refused=f"{sum(lead(found[i]) + margin > 0 for i in away)}/{len(away)}")
    shares = []
    for s, truth, _ in one:
        p = posterior({k: v for k, v in s.items() if k != OTHER}, sharp)
        top = max(p, key=p.get)
        shares.append((p[top], top == truth))
    for low, high in ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 0.98), (0.98, 1.01)):
        some = [h for p, h in shares if low <= p < high]
        report[f"stated {low} to {min(high, 1)}"] = f"{sum(some)}/{len(some)}"
    return dict(sharpness=sharp, agreement=agree, margin=round(margin, 5)), report


if __name__ == "__main__":
    folder = sys.argv[1]
    held = {way: settled(folder, way) for way in WAYS}
    for way, (how, report) in held.items():
        print(way, how, *(f"\n   {k}: {v}" for k, v in report.items()))
    if "--write" in sys.argv:
        way, final = sys.argv[sys.argv.index("--write") + 1 :]
        model = model_of(final, way)
        keep = dict(way=way, development=folder, folder=final, outside=len(outside(model))) | held[way][0]
        FROZEN.write_text(json.dumps(dict(E018=keep), indent=1) + "\n")
        print("wrote", FROZEN)
