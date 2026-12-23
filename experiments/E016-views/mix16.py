"""One model for every view against one per view, always without the tested finder.

mix16.py ENCODER ARM... [--close VIEWS] [--write]. Every arm fits ten times and names each find
once. Results are kept per photograph in runs/E016/scores, so later questions need no refit.
"""

import json
import pickle
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from skullbench import features as f
from skullbench import sides
from skullbench.common import write
from skullbench.sides import FEW, SIDES, Photos
from skullid.species import SPECIES, family

RESULTS = Path("results/E016")
SCORES = Path("runs/E016/scores")
SHARP = 16.0
AMOUNT = 0.0003  # frozen in E015
EARLIER = (f.PANEL, f.CONFIRM, f.FRESH, f.NORTH_TEST, f.DEEP, f.DEEP_TEST)
LISTED = (*EARLIER, f.VIEWS, f.VIEWS_MUSEUM)
OUTSIDE = (f.STRANGERS, f.STRANGERS_TEST, f.OUTSIDE, f.OUTSIDE_TEST, f.VIEWS_OUTSIDE)
NEW = {
    "Alces alces": "deer",
    "Bos taurus": "cattle, sheep and goats",
    "Capra hircus": "cattle, sheep and goats",
    "Dama dama": "deer",
    "Equus caballus": "horses",
}
THIRTY = tuple(sorted(set(SPECIES) - set(NEW)))
OLD = ("Vulpes vulpes", "Martes foina", "Martes martes", "Mustela nivalis", "Sciurus vulgaris")


def kin(label):
    return NEW.get(label) or family(label)


def photos(encoder="bioclip2", names=THIRTY, close=SIDES):
    return Photos(encoder, set(names), LISTED, OUTSIDE, close)


# name: (sides that teach, one direction per side or species, trained layer, side told)
ARMS = dict(
    palate=("below", "species", None, None),
    palate_layer=("below", "species", AMOUNT, None),
    own=("own", "species", None, "known"),
    own_layer=("own", "species", AMOUNT, "known"),
    pooled=("all", "species", None, None),
    pooled_layer=("all", "species", AMOUNT, None),
    sides=("all", "side", None, None),
    sides_layer=("all", "side", AMOUNT, None),
)


def run(data, arm, teach=False, use=None):
    """Scores of every find over the listed names, and of every stranger if they are taught.

    An outside skull is met twice, while its species is taught and while its genus is unknown.
    """
    taught_by, by, amount, _ = ARMS[arm]
    names = data.names
    inside = {k: np.full((len(data.rows), len(names)), np.nan) for k in ("free", "told")}
    away, guess = np.full(len(data.rows), -9.0), np.array([""] * len(data.rows), object)
    met = []
    theirs = np.array([sides.fold(r) for r in data.strangers], int)
    genus = np.array([sides.genus_fold(r["label"]) for r in data.strangers], int)
    where = np.array([r["view"] for r in data.strangers])
    for n in range(sides.FOLDS):
        train = data.folds != n
        if use is not None:
            train &= use
        extra = (theirs != n) & (genus != n) & teach
        for side in SIDES if taught_by == "own" else ("",):
            if taught_by == "own":
                mine, others = train & (data.sides == side), extra & (where == side)
                test, strange = (data.folds == n) & (data.sides == side), where == side
            else:
                mine = train & (data.sides == "below") if taught_by == "below" else train
                others = extra & (where == "below") if taught_by == "below" else extra
                test, strange = data.folds == n, np.ones(len(where), bool)
            fitted = sides.fit(data, mine, by, extra=others, amount=amount, sharp=SHARP)
            test = np.flatnonzero(test)
            found = sides.scores(fitted, data.x[test])
            inside["free"][test] = sides.by_species(fitted, found, names)
            away[test] = sides.beyond(fitted, found, names)
            if by == "side":
                guess[test] = sides.by_side(fitted, found)
                for s in SIDES:
                    some = data.sides[test] == s
                    told = sides.by_species(fitted, found[some], names, s)
                    inside["told"][test[some]] = told
            for i in np.flatnonzero(((theirs == n) | (genus == n)) & strange) if teach else ():
                found = sides.scores(fitted, data.stranger_x[i][None])
                r = data.strangers[i]
                met.append(
                    dict(
                        label=r["label"], key=r["key"], view=r["view"], skull=sides.skull(r),
                        taught=genus[i] != n,
                        scores=sides.by_species(fitted, found, names)[0],
                        beyond=float(sides.beyond(fitted, found, names)[0]),
                    )
                )  # fmt: skip
    return dict(**inside, beyond=away, side=guess, met=met)


def recall(data, scores, side, which=None):
    """Hits and family hits by species for the finds of one view."""
    hit, kins, false = defaultdict(list), defaultdict(list), Counter()
    for i in sides.finds(data, side):
        if which is not None and not which[i]:
            continue
        name = data.names[int(np.nanargmax(scores[i]))]
        truth = data.labels[i]
        hit[truth].append(name == truth)
        kins[truth].append(kin(name) == kin(truth))
        false[name] += name != truth
    return hit, kins, false


def macro(hit, least=FEW, only=None):
    values = [mean(v) for k, v in hit.items() if len(v) >= least and (only is None or k in only)]
    return mean(values) if values else float("nan")


def line(data, scores, least=FEW, only=None):
    """Species and family recall for each view, and their means."""
    row = {}
    for side in SIDES:
        hit, kins, _ = recall(data, scores, side)
        row |= {side: macro(hit, least, only), side + "_family": macro(kins, least, only)}
        row[side + "_hits"] = sum(map(sum, hit.values()))
        if side == "below":
            row["old"] = mean(mean(hit[k]) for k in OLD if hit[k])
            row["fox"] = sum(hit["Vulpes vulpes"])
    row["mean"] = mean(row[s] for s in SIDES)
    row["mean_family"] = mean(row[s + "_family"] for s in SIDES)
    return row


def stored(name):
    return SCORES / (name + ".pkl")


def show(name, row, start=None):
    text = {k: round(v, 3) if isinstance(v, float) else v for k, v in row.items()}
    print(name, json.dumps(text), "" if start is None else f"{time.time() - start:.0f} s", flush=True)


if __name__ == "__main__":
    words = [a for a in sys.argv[1:] if not a.startswith("--")]
    encoder, arms = words[0], words[1:] or list(ARMS)
    close = SIDES
    for a in sys.argv:
        if a.startswith("--close="):
            close = tuple(filter(None, a.split("=")[1].split(",")))
    start, data = time.time(), photos(encoder, close=close)
    print(len(data.rows), Counter(zip(data.worlds, data.sides, strict=True)), len(data.strangers), flush=True)
    SCORES.mkdir(parents=True, exist_ok=True)
    table, tag = [], encoder + "." + ("".join(s[0] for s in close) or "none")
    for arm in arms:
        found = run(data, arm)
        with stored(f"{tag}.{arm}").open("wb") as h:
            pickle.dump(found, h)
        for told in ("free", "told") if ARMS[arm][1] == "side" else ("free",):
            row = line(data, found[told])
            known = "stated" if told == "told" or ARMS[arm][3] else "not needed"
            table.append(dict(encoder=encoder, close=",".join(close), arm=arm, view=known) | row)
            show(f"{tag} {arm} {told}", row, start)
        if ARMS[arm][1] == "side":
            some = data.worlds == "finds"
            right = {s: float(np.mean(found["side"][some & (data.sides == s)] == s)) for s in SIDES}
            show("  view guessed right", right)
    if "--write" in sys.argv:
        RESULTS.mkdir(parents=True, exist_ok=True)
        write(RESULTS / f"arms-{tag}.csv", table)
