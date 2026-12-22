"""Development scores for thirty species, always without the tested finder's skulls.

mix14.py [--write]. Compares the frozen E013 recipe with two answers to missing museum
worlds, fewer finds per species, close-ups and less style suppression (amendment 1), and
three scores for refusing species that are not on the list.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

import numpy as np

from skullbench import sets
from skullbench.common import digest, write
from skullbench.features import (
    BANK,
    CONFIRM,
    ENDS,
    FRESH,
    NORTH,
    PANEL,
    STRANGERS,
    vectors,
)
from skullbench.style import museum, stacks
from skullid import worlds
from skullid.evidence import SHARPNESS
from skullid.species import SPECIES, family
from skullid.whiten import unit

RESULTS = Path("results/E014")
FROZEN = json.loads(Path("experiments/E013-size-finders/frozen.json").read_text())
CHOSEN = Path(__file__).resolve().parent / "frozen.json"
FOLDS = 10
FEW = 8
REFUSED = 0.1  # share of listed finds that may be turned away
RELATIVES = {  # families of the species that stay off the list
    "Callosciurus notatus": "squirrels",
    "Sundasciurus tenuis": "squirrels",
    "Rattus rattus": "rats and mice",
    "Capra hircus": "cattle, sheep and goats",
    "Alces alces": "deer",
    "Muntiacus reevesi": "deer",
}


def owner(r):
    """Finds by one observer travel together. Museum skulls are their own unit."""
    return r["catalog"] if r["kind"] == "field" else r["key"]


def fold(r):
    return int(digest("E013:" + str(owner(r))), 16) % FOLDS


def world(r):
    return {"field": "finds", "naturalis": "naturalis"}.get(r["kind"], "museums")


class Data:
    """Every reference skull on the list, and the strangers used to tune refusal."""

    def __init__(self, encoder="bioclip2", close=False, spent=()):
        old = [r | dict(kind="naturalis", set=BANK) for r in sets.load(BANK)[0]]
        new = [r | dict(set=NORTH) for r in sets.load(NORTH)[0]]
        views = [stacks(encoder, old, inputs=("rgb",))["rgb"]]
        views.append(stacks(encoder, museum(new), NORTH, ("rgb",))["rgb"])
        bank = old + museum(new)
        others = [r for r in new if r["kind"] != "naturalis"]
        for name in (PANEL, CONFIRM, FRESH, *spent):
            # Confirmation skulls may join only once they are spent. Museum ones lack renderings.
            fresh = [r | dict(set=name) for r in sets.load(name)[0]]
            others += [r for r in fresh if r["kind"] != "naturalis"]
        listed = np.array([r["label"] in SPECIES for r in bank])
        self.views = np.concatenate(views)[listed]
        self.rows = [r for r in bank + others if r["label"] in SPECIES]
        self.strangers = [r for r in others if r["label"] not in SPECIES]
        self.strangers += [r | dict(set=STRANGERS) for r in sets.load(STRANGERS)[0]]
        names = (BANK, NORTH, PANEL, CONFIRM, FRESH, STRANGERS, *spent)
        found = {(s, k): v["rgb"] for s in names for k, v in vectors(encoder, s).items()}
        if close:
            near = {(s, k): v for s in names for k, v in vectors(encoder, s, True).items()}
            ends = lambda r: [near[r["set"], r["key"]][m] for m in ENDS]  # noqa: E731
            # Every rendering of a skull is joined with the same close-ups.
            pairs = [np.array(ends(r))[:, None] for r in self.rows[: len(self.views)]]
            self.views = np.stack(
                [worlds.blend(v, e) for v, e in zip(self.views, pairs, strict=True)]
            )
            by_key = {(r["set"], r["key"]): r for r in self.rows + self.strangers}
            found = {k: worlds.blend(found[k], ends(r)) for k, r in by_key.items()}
        self.x = unit(np.array([found[r["set"], r["key"]] for r in self.rows]))
        self.stranger_x = unit(np.array([found[r["set"], r["key"]] for r in self.strangers]))
        self.labels = np.array([r["label"] for r in self.rows])
        self.worlds = np.array([world(r) for r in self.rows])
        self.rendered = np.arange(len(self.views))
        self.folds = np.array([-1 if r["kind"] == "naturalis" else fold(r) for r in self.rows])
        self.order = [digest("E014:" + r["key"]) for r in self.rows]
        self.names = np.array(sorted(SPECIES))
        self.models = {}

    def few(self, train, limit):
        """At most this many finds per species, in hash order."""
        kept, count = train.copy(), Counter()
        for i in sorted(np.flatnonzero(train & (self.worlds == "finds")), key=self.order.__getitem__):
            count[self.labels[i]] += 1
            kept[i] = count[self.labels[i]] <= limit
        return kept

    def fit(self, train, mode, limit=None, shrinkage=FROZEN["shrinkage"]):
        train = train if limit is None else self.few(train, limit)
        where = np.flatnonzero(train)
        rendered = np.searchsorted(where, self.rendered[train[self.rendered]])
        args = (self.x[where], self.labels[where])
        views = self.views[train[self.rendered]]
        key = train.tobytes(), shrinkage
        if key not in self.models:
            self.models[key] = worlds.transform(*args, rendered, views, shrinkage)
        model = self.models[key]
        fitted = worlds.fit(
            *args, self.worlds[where], rendered, views, shrinkage, mode, model
        )
        if list(fitted["names"]) != list(self.names):
            raise ValueError("A species has no references")
        return fitted

    def held_out(self, mode, limit=None, shrinkage=FROZEN["shrinkage"]):
        """Similarities of every outside skull and stranger without its own observer."""
        inside = np.full((len(self.rows), len(self.names)), np.nan)
        strange = np.zeros((len(self.strangers), len(self.names)))
        theirs = np.array([fold(r) for r in self.strangers])
        for f in range(FOLDS):
            fitted = self.fit(self.folds != f, mode, limit, shrinkage)
            test = self.folds == f
            inside[test] = worlds.scores(fitted, self.x[test])
            strange[theirs == f] = worlds.scores(fitted, self.stranger_x[theirs == f])
        return inside, strange


def tally(rows, guesses):
    """Hits by species, families hit by species, and wrong answers by the name given."""
    hit, kin, false = defaultdict(list), defaultdict(list), Counter()
    for r, g in zip(rows, guesses, strict=True):
        hit[r["label"]].append(g == r["label"])
        kin[r["label"]].append(family(g) == family(r["label"]))
        false[g] += g != r["label"]
    return hit, kin, false


def macro(hit, least=5):
    return mean(mean(v) for v in hit.values() if len(v) >= least)


def posterior(scores, sharpness):
    weight = np.exp(sharpness * (scores - scores.max(1, keepdims=True)))
    return weight / weight.sum(1, keepdims=True)


def sharpness(scores, truth):
    """Which strength of similarity differences explains held-out names best."""
    column = {k: i for i, k in enumerate(sorted(SPECIES))}
    at = [column[k] for k in truth]
    share = 1 / np.array([Counter(truth)[k] for k in truth])

    def loss(s):
        return -(share * np.log(posterior(scores, s)[range(len(at)), at].clip(1e-12))).sum()

    return min(SHARPNESS, key=loss)


def confidence(scores, sharp):
    """Three ways to say how well the best name fits."""
    top = np.sort(scores, 1)
    return dict(
        similarity=top[:, -1],
        gap=top[:, -1] - top[:, -2],
        probability=posterior(scores, sharp).max(1),
    )


def shares(rows):
    """Weights that give every species the same say."""
    count = Counter(r["label"] for r in rows)
    return np.array([1 / count[r["label"]] for r in rows]) / len(count)


def separation(known, strange, a, b):
    """Chance that a listed skull scores above a stranger, species counted equally."""
    above = (known[:, None] > strange[None]) + 0.5 * (known[:, None] == strange[None])
    return float(a @ above @ b)


def threshold(values, share, refused=REFUSED):
    order = np.argsort(values)
    return float(values[order][np.searchsorted(np.cumsum(share[order]), refused)])


def separate(data, inside, strange, finds):
    """Sharpness, and for each refusal score its threshold and what gets past it."""
    tested = [r for r, t in zip(data.rows, finds, strict=True) if t]
    sharp = sharpness(inside[finds], [r["label"] for r in tested])
    known, unknown = confidence(inside[finds], sharp), confidence(strange, sharp)
    a, b, out = shares(tested), shares(data.strangers), []
    for name in known:
        cut = threshold(known[name], a)
        row = dict(score=name, separation=separation(known[name], unknown[name], a, b))
        out.append(row | dict(threshold=cut, strangers_named=float(b @ (unknown[name] >= cut))))
    return sharp, out


def chosen():
    """The setting frozen for the confirmation, in the form settings() yields."""
    frozen = json.loads(CHOSEN.read_text())
    return {k: frozen[k] for k in ("close", "mode", "limit", "shrinkage")}, frozen


def settings():
    """The three modes with and without a cap, then close-ups and less suppression."""
    for limit in (None, FEW):
        for mode in worlds.MODES:
            yield dict(close=False, mode=mode, limit=limit, shrinkage=FROZEN["shrinkage"])
    for close, shrinkage in ((False, 0.3), (True, 0.6), (True, 0.3)):
        for mode in worlds.MODES:
            yield dict(close=close, mode=mode, limit=None, shrinkage=shrinkage)


def evaluate(data, setting):
    """One row of the table, with the similarities behind it."""
    finds, outside = data.worlds == "finds", data.folds >= 0
    how = {k: v for k, v in setting.items() if k != "close"}
    inside, strange = data.held_out(**how)
    guess = data.names[np.nan_to_num(inside, nan=-9).argmax(1)]
    pick = lambda mask: [r for r, t in zip(data.rows, mask, strict=True) if t]  # noqa: E731
    hit, kin, false = tally(pick(finds), guess[finds])
    museums, _, _ = tally(pick(outside & ~finds), guess[outside & ~finds])
    named, times = false.most_common(1)[0]
    row = setting | dict(limit=setting["limit"] or "all", species=macro(hit), family=macro(kin))
    row |= dict(most_false=named, times=times, museums=sum(map(sum, museums.values())))
    return row | {k: f"{sum(hit[k])}/{len(hit[k])}" for k in sorted(hit)}, inside, strange, guess


if __name__ == "__main__":
    sides = {close: Data(close=close) for close in (False, True)}
    data = sides[False]
    print(len(data.rows), "references", Counter(data.worlds), len(data.strangers), "strangers")
    table, refusal = [], []
    final = chosen()[0] if CHOSEN.exists() else None
    for setting in settings():
        row, inside, strange, guess = evaluate(sides[setting["close"]], setting)
        table.append(row)
        print(*(f"{v:.3f}" if isinstance(v, float) else v for v in list(row.values())[:9]), flush=True)
        sharp, cuts = separate(data, inside, strange, data.worlds == "finds")
        refusal += [setting | dict(sharpness=sharp) | cut for cut in cuts]
        if setting == final:
            detail = [
                dict(key=r["key"], set=r["set"], kind=r["kind"], quality=r.get("quality", ""))
                | dict(truth=r["label"], guess=str(guess[i]), hit=int(guess[i] == r["label"]))
                | dict(family=int(family(guess[i]) == family(r["label"])))
                for i, r in enumerate(data.rows)
                if data.folds[i] >= 0
            ]
    if "--write" in sys.argv:
        RESULTS.mkdir(parents=True, exist_ok=True)
        write(RESULTS / "mixtures.csv", table)
        write(RESULTS / "refusal.csv", refusal)
        if final:
            write(RESULTS / "development.csv", detail)
