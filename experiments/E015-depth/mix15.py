"""Averages, a trained layer and an "another mammal" class, always without the tested finder.

mix15.py folds A/B | score [--write]. Every fold leaves out one tenth of the observers and one tenth of
the outside genera. An outside skull is therefore met twice, once while its species is still
taught and once while its whole genus is unknown.
"""

import json
import pickle
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from skullbench.common import digest, write
from skullbench.features import DEEP, NORTH_TEST, OUTSIDE, STRANGERS, STRANGERS_TEST
from skullbench.north import FOLDS, Data, fold, macro, tally
from skullbench.north import THIRTY as SPECIES
from skullid import layer, whiten, worlds

RESULTS = Path("results/E015")
CACHE = Path("runs/E015")
E014 = json.loads(Path("experiments/E014-thirty/frozen.json").read_text())
SHARP = E014["sharpness"]
# The first list, without the bats, which nobody photographs from below.
OLD = ("Vulpes vulpes", "Martes foina", "Martes martes", "Mustela nivalis", "Sciurus vulgaris")
AMOUNTS = (0.01, 0.003, 0.001, 0.0003, 0.0001)
SPENT, OTHERS = (NORTH_TEST, DEEP), (STRANGERS, STRANGERS_TEST, OUTSIDE)
LISTED = np.array(sorted(SPECIES))
ENOUGH = 5  # finds before a species counts in the mean


def everything():
    """All references that may be scored in development."""
    return Data(close=True, spent=SPENT, outside=OTHERS)


def genus_fold(label):
    return int(digest("E015:" + label.split()[0]), 16) % FOLDS


def rehearse(data, f, teach, shrinkage=E014["shrinkage"], mode=E014["mode"], use=None):
    """Fit fold f without its observers and genera. Style-free training and test vectors."""
    theirs = np.array([fold(r) for r in data.strangers], int)
    genus = np.array([genus_fold(r["label"]) for r in data.strangers], int)
    labels = np.array([r["label"] for r in data.strangers])
    mine = data.folds != f
    if use is not None:
        mine &= use
    taught = (theirs != f) & (genus != f) & teach
    x = np.concatenate([data.x[mine], data.stranger_x[taught]])
    names = np.concatenate([data.labels[mine], labels[taught]])
    place = np.concatenate([data.worlds[mine], np.full(taught.sum(), "finds")])
    rendered, views = np.arange(mine[data.rendered].sum()), data.views[mine[data.rendered]]
    fitted = worlds.fit(x, names, place, rendered, views, shrinkage, mode)
    style = fitted["centre"], fitted["matrix"]
    z = whiten.apply(style, x)
    flat = whiten.apply(style, views.reshape(-1, views.shape[-1]))
    z[rendered] = flat.reshape(views.shape).mean(1)
    met = (theirs == f) | (genus == f)
    return dict(
        fitted=fitted,
        z=z.astype(np.float32),
        labels=names,
        worlds=place,
        test=np.flatnonzero(data.folds == f),
        new=whiten.apply(style, data.x[data.folds == f]),
        strange=np.flatnonzero(met),
        taught=genus[met] != f,
        other=whiten.apply(style, data.stranger_x[met]),
    )


def by_average(part):
    """Similarity to every average. Listed finds first, then strangers."""
    d = part["fitted"]["directions"].T
    return part["new"] @ d, part["other"] @ d


def by_layer(part, amount, sharp=SHARP):
    """The same after training a correction, on the scale of similarities."""
    names, start = part["fitted"]["names"], sharp * part["fitted"]["directions"]
    target = np.searchsorted(names, part["labels"])
    weight = layer.balanced(part["labels"], part["worlds"])
    w, b = layer.train(part["z"], target, weight, start, amount)
    return (part["new"] @ w.T + b) / sharp, (part["other"] @ w.T + b) / sharp


def lump(scores, sharp=SHARP):
    """One score for all outside species together, so that their probabilities add up."""
    if not scores.shape[1]:
        return np.full(len(scores), -9.0)
    return np.log(np.exp(sharp * scores).sum(1)) / sharp


def gather(data, parts, scored):
    """Scores over the listed names and the outside share, for every tested skull."""
    inside, beyond = np.full((len(data.rows), len(LISTED)), -9.0), np.full(len(data.rows), -9.0)
    met = []
    for part, (new, other) in zip(parts, scored, strict=True):
        names = part["fitted"]["names"]
        at = np.searchsorted(names, LISTED)
        rest = np.setdiff1d(np.arange(len(names)), at)
        inside[part["test"]], beyond[part["test"]] = new[:, at], lump(new[:, rest])
        far = lump(other[:, rest])
        for i, taught, s, b in zip(part["strange"], part["taught"], other[:, at], far, strict=True):
            r = data.strangers[i]
            met.append(dict(label=r["label"], key=r["key"], taught=bool(taught), scores=s, beyond=b))
    return inside, beyond, met


def even(groups):
    return mean(mean(v) for v in groups.values()) if groups else 0.0


def summary(data, inside, beyond, met, margin=0.0):
    """Recall on finds with and without the outside class, and strangers it catches.

    A higher margin sends more skulls to the outside class, as in skullid.identify.
    """
    finds = np.flatnonzero(data.worlds == "finds")
    rows = [data.rows[i] for i in finds]
    guess = LISTED[inside[finds].argmax(1)]
    away = beyond[finds] + margin > inside[finds].max(1)
    hit, kin, false = tally(rows, guess)
    turned, right = defaultdict(list), defaultdict(list)
    for r, g, a in zip(rows, guess, away, strict=True):
        turned[r["label"]].append(bool(a))
        right[r["label"]].append(bool(g == r["label"] and not a))
    caught = {True: defaultdict(list), False: defaultdict(list)}
    for r in met:
        caught[r["taught"]][r["label"]].append(bool(r["beyond"] + margin > r["scores"].max()))
    row = dict(species=macro(hit, ENOUGH), family=macro(kin, ENOUGH))
    row |= dict(old=mean(mean(hit[k]) for k in OLD), skulls=sum(map(sum, hit.values())))
    row |= dict(turned_away=even(turned), species_with_class=macro(right, ENOUGH))
    row |= dict(taught_caught=even(caught[True]), unknown_caught=even(caught[False]))
    return row, dict(hit=hit, kin=kin, false=false, guess=guess, away=away, caught=caught)


def cached(teach):
    parts = []
    for f in range(FOLDS):
        with (CACHE / f"fold-{int(teach)}-{f}.pkl").open("rb") as h:
            parts.append(pickle.load(h))
    return parts


def show(name, row, start):
    print(name, {k: round(v, 3) for k, v in row.items()}, round(time.time() - start), "s", flush=True)


if __name__ == "__main__":
    start, data = time.time(), everything()
    print(len(data.rows), "references", Counter(data.worlds), len(data.strangers), "outside", flush=True)
    if sys.argv[1] == "folds":
        part, count = map(int, sys.argv[2].split("/"))
        for teach, f in [(t, f) for t in (False, True) for f in range(FOLDS)][part::count]:
            with (CACHE / f"fold-{int(teach)}-{f}.pkl").open("wb") as h:
                pickle.dump(rehearse(data, f, teach), h)
        sys.exit()
    table = []
    for teach in (False, True):
        parts = cached(teach)
        for amount in (None, *AMOUNTS):
            scored = [by_average(p) if amount is None else by_layer(p, amount) for p in parts]
            row, _ = summary(data, *gather(data, parts, scored))
            name = dict(outside_taught=teach, layer="none" if amount is None else amount)
            table.append(name | row)
            show(name, row, start)
    if "--write" in sys.argv:
        RESULTS.mkdir(parents=True, exist_ok=True)
        write(RESULTS / "mixtures.csv", table)
