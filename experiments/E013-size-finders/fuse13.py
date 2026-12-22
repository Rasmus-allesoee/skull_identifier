"""What does skull length add when it is exact, rough, wrong or missing?

The length model only ever learns from Naturalis. Finds carry no length, so for them the
length is drawn from the Naturalis skulls of the same species and the gain is simulated.
"""

import json
from collections import defaultdict
from pathlib import Path
from statistics import NormalDist, mean

import numpy as np
from inputs13 import RESULTS
from recipes13 import FAMILY, RECIPES, cosines, features, records, shrinkage, top

from skullbench.common import rows, write
from skullbench.features import FRESH, vectors, BANK
from skullbench.style import stacks
from skullid import whiten
from skullid.evidence import ERROR, fit_lengths, fit_sharpness, length_terms, posterior

QUANTILES = [NormalDist().inv_cdf((i + 0.5) / 41) for i in range(41)]
WAYS = ("missing", "exact", "rough", "wrong")


def left_out(recipe, bank):
    """Similarities of every Naturalis skull when it is left out, cached because it is slow."""
    path = Path("runs/E013") / f"left-out-{recipe}.json"
    if path.exists():
        return json.loads(path.read_text())
    r, labels = RECIPES[recipe], np.array([x["label"] for x in bank])
    names, out = sorted(set(labels)), []
    plain = vectors(r["encoder"], BANK)
    views = stacks(r["encoder"], bank)[r["input"]] if r["suppressed"] else None
    amount = shrinkage(r, bank) if r["suppressed"] else None
    for i in range(len(bank)):
        rest = np.arange(len(bank)) != i
        if r["suppressed"]:
            model = whiten.fit(views[rest], labels[rest], amount)
            refs = np.stack([whiten.apply(model, v) for v in views[rest]]).mean(1)
            query = whiten.apply(model, views[i, :1])[0]
        else:
            refs = whiten.unit(np.array([plain[x["key"]][r["input"]] for x in bank]))[rest]
            query = whiten.unit(np.array(plain[bank[i]["key"]][r["input"]]))
        centres = [whiten.unit(refs[labels[rest] == k].mean(0)) for k in names]
        out.append({k: float(query @ c) for k, c in zip(names, centres, strict=True)})
    path.write_text(json.dumps(out))
    return out


def answers(scores, sharpness, model, mm, way):
    """Yield weight and best species, integrating over measurement error when rough."""
    if way == "missing" or mm is None:
        yield 1.0, top(posterior(scores, sharpness))
    elif way == "exact":
        yield 1.0, top(posterior(scores, sharpness, length_terms(model, mm)))
    elif way == "wrong":
        for factor in (1.5, 1 / 1.5):
            yield 0.5, top(posterior(scores, sharpness, length_terms(model, mm * factor)))
    else:
        for z in QUANTILES:
            said = mm * float(np.exp(z * ERROR["rough"]))
            term = length_terms(model, said, "rough")
            yield 1 / len(QUANTILES), top(posterior(scores, sharpness, term))


def recall(scores, sharpness, model, mm, way, label):
    found = [(w, g) for w, g in answers(scores, sharpness, model, mm, way)]
    species = sum(w for w, g in found if g == label)
    return species, sum(w for w, g in found if FAMILY[g] == FAMILY[label])


if __name__ == "__main__":
    bank, others = records()
    size = {r["key"]: float(r["length_mm"]) for r in rows(RESULTS / "lengths.csv")}
    labels = [r["label"] for r in bank]
    whole = fit_lengths([size[r["key"]] for r in bank], labels)
    print("spread", round(whole["spread"], 4), {k: round(float(np.exp(v)), 1) for k, v in whole["centres"].items()})
    drawn = defaultdict(list)
    for r in bank:
        drawn[r["label"]].append(size[r["key"]])
    table = []

    def add(recipe, where, items):
        """items yields label and a list of (scores, sharpness, model, mm)."""
        cells = defaultdict(list)
        for label, cases in items:
            for way in WAYS:
                got = [recall(*case, way, label) for case in cases]
                cells[label, way].append(tuple(mean(x) for x in zip(*got, strict=True)))
        for (label, way), v in sorted(cells.items()):
            row = dict(recipe=recipe, where=where, truth=label, length=way, n=len(v))
            table.append(row | dict(species=sum(a for a, _ in v), family=sum(b for _, b in v)))

    for recipe in ("rgb", "black", "plain"):
        loo = left_out(recipe, bank)
        sharp = fit_sharpness(loo, labels)
        inside = []
        for i, r in enumerate(bank):
            rest = [x for x in bank if x["key"] != r["key"]]
            model = fit_lengths([size[x["key"]] for x in rest], [x["label"] for x in rest])
            inside.append((r["label"], [(loo[i], sharp, model, size[r["key"]])]))
        add(recipe, "Naturalis, left out", inside)
        lookup = features(RECIPES[recipe], bank, others)
        scores = dict(zip((r["key"] for r in others), cosines(bank, others, lookup), strict=True))
        measured = [r for r in others if r["key"] in size]
        add(recipe, "museums, measured", [(r["label"], [(scores[r["key"]], sharp, whole, size[r["key"]])]) for r in measured])
        finds = [r for r in others if r["set"] == FRESH and r["kind"] == "field"]
        add(recipe, "finds, simulated", [(r["label"], [(scores[r["key"]], sharp, whole, mm) for mm in drawn[r["label"]]]) for r in finds])
        print("==", recipe, "sharpness", sharp)
        for where in ("Naturalis, left out", "museums, measured", "finds, simulated"):
            mine = [r for r in table if (r["recipe"], r["where"]) == (recipe, where)]
            for label in sorted({r["truth"] for r in mine}):
                cell = {r["length"]: r for r in mine if r["truth"] == label}
                print(f"  {where[:9]:10}{label[:22]:23}{cell['exact']['n']:4}", *(f"{w} {cell[w]['species']:.1f}/{cell[w]['family']:.1f}" for w in WAYS))
    write(RESULTS / "length-gain.csv", table)
