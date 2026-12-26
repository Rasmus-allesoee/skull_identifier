"""Set the confidence of the models of E018 on development finds and store what will be asked once. Scores no locked photograph.

freeze18.py plain RUN OUT       learns the naming step of an earlier run again without its pasted pictures
freeze18.py show RUN [RUN]      names the development finds with one model, or with a colour and a grey one that answer together
freeze18.py write COLOUR GREY COLOUR-FINAL GREY-FINAL

A run is a folder that arms.py filled without the development finds. A final was taught by everyone with the same settings. The shipped code does the
naming. Sharpness, the worth of a second photograph and the margin for another mammal follow as in E017. write puts the pair in
frozen.json, and beside it each of its halves, which are only reported.
"""

import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "E017-tuning"))
from final17 import AGREE, COST, SHARP, joined, loss, outside  # noqa: E402

from skullbench import sets, wide  # noqa: E402
from skullbench.common import rows  # noqa: E402
from skullid.evidence import OTHER, posterior  # noqa: E402
from skullid.identify import paired, seen  # noqa: E402
from skullid.species import SPECIES, family  # noqa: E402

FROZEN = Path(__file__).resolve().parent / "frozen.json"
WAY = "both"
FEW = 60  # finds among the teachers, below which colour has no say. The limit of the pasting on 25 December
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


def held_by(folder):
    return json.loads((Path(folder) / "names.json").read_text())


def few_of(folder):
    """The listed names that finders hardly photographed."""
    count = Counter(r["label"] for r in held_by(folder)["rows"] if r["role"] == "teach" and r["world"] == "finds")
    return sorted(k for k in SPECIES if count[k] < FEW)


def arm(folders, few=(), later=False):
    """(model, settings, vectors by photograph) of one run, or of a colour and a grey run that answer together."""
    models = [model_of(f, WAY) for f in folders]
    how = [dict(outside=outside(m), sharpness=float(m["blend"])) for m in models]
    x = []
    for f in folders:
        held = held_by(f)
        x.append(dict(zip(held["later" if later else "names"], vectors(f, WAY, "later" if later else "tuned"), strict=True)))
    if len(folders) == 1:
        return models[0], how[0], x[0]
    return paired(models), dict(members=how, few=list(few)), {n: np.stack([one[n] for one in x]) for n in x[0]}


def without_pasted(folder, out):
    """The same run with a naming step that no pasted picture taught."""
    held, out = held_by(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    keep = [i for i, r in enumerate(held["rows"]) if r["role"] != "pasted"]
    mine = [held["rows"][i] for i in keep]
    for w in ("photo", "alone"):
        np.save(out / f"tuned-{w}.npy", np.load(Path(folder) / f"tuned-{w}.npy")[keep])
    (out / "names.json").write_text(json.dumps(dict(names=[held["names"][i] for i in keep], rows=mine)))
    teach = np.array([r["role"] == "teach" for r in mine])
    label, view, world = (np.array([r[k] for r in mine])[teach] for k in ("label", "view", "world"))
    fitted = wide.fit(vectors(out, WAY)[teach], label, view, world, np.array([float(r["trust"] or 0) for r in mine])[teach], prior=1.0)
    names, sides = zip(*fitted["keys"], strict=True)
    arrays = dict(centre=fitted["style"][0], matrix=fitted["style"][1], directions=fitted["directions"], offsets=fitted["offsets"])
    np.savez(out / f"model-{WAY}.npz", names=np.array(names), sides=np.array(sides), blend=16.0, **{k: v.cpu().numpy() for k, v in arrays.items()})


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


def settled(folders, few=()):
    """(settings, report) of one arm on the development finds."""
    model, how, x = arm(folders, few)
    held = held_by(folders[0])
    check = [i for i, r in enumerate(held["rows"]) if r["role"] == "check"]
    mine, names = [held["rows"][i] for i in check], [held["names"][i] for i in check]
    found = [seen(model, how, x[n])[0] for n in names]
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
    what, *folders = sys.argv[1:]
    if what == "plain":
        without_pasted(*folders)
    elif what == "show":
        how, report = settled(folders, few_of(folders[-1]))
        print(how, *(f"\n   {k}: {v}" for k, v in report.items()))
    elif what == "write":
        colour, grey, *finals = folders
        few, frozen = few_of(grey), {}
        for name, development, final in (("E018", [colour, grey], finals), ("grey alone", [grey], finals[1:]), ("colour alone", [colour], finals[:1])):
            frozen[name] = dict(development=development, folders=final, few=few) | settled(development, few)[0]
        FROZEN.write_text(json.dumps(frozen, indent=1) + "\n")
        print("wrote", FROZEN, json.dumps(frozen))
