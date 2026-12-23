"""Does skull length pay now that small mustelids compete? Measured museum skulls only.

gain14.py [--write]. Every skull is left out of the image references and of the lengths. Exact
means the measured value, rough a guess with 15% error, wrong a value 1.5 times too long.
"""

import math
import sys
from collections import defaultdict
from statistics import NormalDist

import numpy as np
from mix14 import RESULTS, Data, chosen

from skullbench.common import digest, rows, write
from skullbench.north import FOLDS
from skullbench.north import THIRTY as SPECIES
from skullid import worlds
from skullid.evidence import ERROR, fit_lengths, length_terms
from skullid.species import TYPICAL, family

SMALL = ("Mustela nivalis", "Mustela erminea", "Mustela putorius")
OTHERS = ("Neogale vison", "Martes foina", "Martes martes", "Talpa europaea")
OTHERS += ("Sciurus carolinensis", "Sciurus vulgaris", "Erinaceus europaeus")
QUANTILES = [NormalDist().inv_cdf((i + 0.5) / 41) for i in range(41)]
REGIONAL = 0.09  # shift of species means between museums, estimated in E013


def size_of():
    """Every length measured beside a ruler, by skull."""
    return {r["key"]: float(r["length_mm"]) for r in rows(RESULTS / "lengths.csv")}


def lengths(size, labels):
    """Measured species with their shared spread, all others from rough adult values."""
    model = fit_lengths(size, labels) | dict(regional=REGIONAL)
    own = {k: TYPICAL[k][1] for k in SPECIES if k not in model["centres"]}
    model["centres"] |= {k: math.log(TYPICAL[k][0]) for k in own}
    if set(model["centres"]) != set(SPECIES):
        raise ValueError("A species has no length")
    return model | dict(own=own)


def best(scores, names, sharp, model, mm, how):
    weight = sharp * scores
    terms = length_terms(model, mm, how)
    if terms:
        weight = weight + np.log([terms[k] for k in names])
    return names[int(np.argmax(weight))]


def answers(scores, names, sharp, model, mm):
    """Names under each condition. Rough is averaged over an even grid of errors."""
    yield "none", [best(scores, names, sharp, model, None, "exact")]
    yield "exact", [best(scores, names, sharp, model, mm, "exact")]
    guesses = [mm * math.exp(ERROR["rough"] * q) for q in QUANTILES]
    yield "rough", [best(scores, names, sharp, model, g, "rough") for g in guesses]
    yield "wrong", [best(scores, names, sharp, model, 1.5 * mm, "exact")]


if __name__ == "__main__":
    setting, frozen = chosen()
    data, sharp = Data(close=setting.pop("close")), frozen["sharpness"]
    size = size_of()
    known = [i for i, r in enumerate(data.rows) if r["key"] in size]
    tested = [i for i in known if data.labels[i] in SMALL + OTHERS]
    inside, _ = data.held_out(**setting)
    outside = data.folds >= 0
    # Naturalis skulls are left out ten at a time by hash, since they never leave otherwise.
    part = np.array([int(digest("E014:" + r["key"]), 16) % FOLDS for r in data.rows])
    for f in range(FOLDS):
        mine = np.array([i for i in tested if data.folds[i] < 0 and part[i] == f])
        if len(mine):
            train = np.ones(len(data.rows), dtype=bool)
            train[(part == f) & ~outside] = False
            inside[mine] = worlds.scores(data.fit(train, **setting), data.x[mine])
    table = []
    for i in tested:
        others = [j for j in known if j != i]
        model = lengths([size[data.rows[j]["key"]] for j in others], list(data.labels[others]))
        mm = size[data.rows[i]["key"]]
        for how, got in answers(inside[i], data.names, sharp, model, mm):
            truth = data.labels[i]
            row = dict(key=data.rows[i]["key"], world=data.worlds[i], truth=truth, length=how)
            row |= dict(mm=mm, species=float(np.mean([g == truth for g in got])))
            row |= dict(family=float(np.mean([family(g) == family(truth) for g in got])))
            table.append(row | dict(named=got[0] if len(got) == 1 else ""))
    print("sharpness", sharp)
    total = defaultdict(float)
    for r in table:
        for name in (r["truth"], "small mustelids" if r["truth"] in SMALL else "others"):
            total[name, r["length"]] += r["species"]
            total[name, "n"] += r["length"] == "none"
    for name in (*SMALL, "small mustelids", *OTHERS, "others"):
        line = " ".join(f"{how} {total[name, how]:.1f}" for how in ("none", "exact", "rough", "wrong"))
        print(f"{name:22} of {total[name, 'n']:.0f}: {line}")
    if "--write" in sys.argv:
        write(RESULTS / "length-gain.csv", table)
