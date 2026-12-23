"""Score every outside skull of the north list without its own finder's skulls.

Data gathers the locked reference sets with their vectors. held_out fits the recipe ten times,
each time without one tenth of the observers. The tallies below count species equally.
"""

from collections import Counter, defaultdict
from statistics import mean

import numpy as np

from skullbench import sets
from skullbench.common import digest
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

# The list of E014 and E015. Later names must not change what those experiments scored.
THIRTY = tuple(sorted(set(SPECIES) - {"Alces alces", "Bos taurus", "Equus caballus"}))
FOLDS = 10
SHRINKAGE = 0.6  # frozen in E013 and kept in E014
REFUSED = 0.1  # share of listed finds that may be turned away


def owner(r):
    """Finds by one observer travel together. Museum skulls are their own unit."""
    return r["catalog"] if r["kind"] == "field" else r["key"]


def fold(r):
    return int(digest("E013:" + str(owner(r))), 16) % FOLDS


def world(r):
    return {"field": "finds", "naturalis": "naturalis"}.get(r["kind"], "museums")


class Data:
    """Every reference skull on the list, and the strangers used to tune refusal."""

    def __init__(self, encoder="bioclip2", close=False, spent=(), outside=(STRANGERS,)):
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
        listed = np.array([r["label"] in THIRTY for r in bank])
        self.views = np.concatenate(views)[listed]
        self.rows = [r for r in bank + others if r["label"] in THIRTY]
        self.strangers = [r for r in others if r["label"] not in THIRTY]
        for name in outside:
            self.strangers += [r | dict(set=name) for r in sets.load(name)[0]]
        names = (BANK, NORTH, PANEL, CONFIRM, FRESH, *outside, *spent)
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
        self.names = np.array(sorted(THIRTY))
        self.models = {}

    def few(self, train, limit):
        """At most this many finds per species, in hash order."""
        kept, count = train.copy(), Counter()
        for i in sorted(
            np.flatnonzero(train & (self.worlds == "finds")), key=self.order.__getitem__
        ):
            count[self.labels[i]] += 1
            kept[i] = count[self.labels[i]] <= limit
        return kept

    def fit(self, train, mode, limit=None, shrinkage=SHRINKAGE):
        train = train if limit is None else self.few(train, limit)
        where = np.flatnonzero(train)
        rendered = np.searchsorted(where, self.rendered[train[self.rendered]])
        args = (self.x[where], self.labels[where])
        views = self.views[train[self.rendered]]
        key = train.tobytes(), shrinkage
        if key not in self.models:
            self.models[key] = worlds.transform(*args, rendered, views, shrinkage)
        model = self.models[key]
        fitted = worlds.fit(*args, self.worlds[where], rendered, views, shrinkage, mode, model)
        if list(fitted["names"]) != list(self.names):
            raise ValueError("A species has no references")
        return fitted

    def held_out(self, mode, limit=None, shrinkage=SHRINKAGE):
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
    column = {k: i for i, k in enumerate(sorted(THIRTY))}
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
