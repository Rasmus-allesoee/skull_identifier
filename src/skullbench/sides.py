"""Skulls photographed from below, above and the side, scored without their own finder.

Photos gathers the locked sets of one encoder. fit turns training photographs into one direction per
species, per side or pooled over sides, in a space where photographic style counts less.
Photographs of one skull and of one finder always share a fold.
"""

from collections import Counter

import numpy as np

from skullbench import sets
from skullbench.common import digest
from skullbench.features import BANK, ENDS, NORTH, vectors
from skullbench.north import FOLDS, world
from skullbench.style import museum, stacks
from skullid import layer, whiten, worlds
from skullid.whiten import unit

SIDES = ("below", "above", "side")
FEW = 5  # finds of a species in one view before it counts in the mean of that view


def skull(r):
    """All photographs of one physical skull share this name."""
    if r["kind"] == "field":
        return f"{r['label']}:{str(r['record'])[-6:]}"
    return f"{r.get('source', 'Naturalis')}:{r['catalog']}"


def fold(r):
    """Finders as in E013 to E015. Museum skulls keep all their photographs together."""
    who = r["catalog"] if r["kind"] == "field" else skull(r)
    return int(digest("E013:" + str(who)), 16) % FOLDS


class Photos:
    """Rows, vectors, labels, sides and worlds of every reference and every stranger.

    close names the sides whose photographs also have two close-ups.
    """

    def __init__(self, encoder, names, listed, outside=(), close=SIDES):
        old = [r | dict(kind="naturalis", set=BANK) for r in sets.records_of(BANK)]
        new = [r | dict(set=NORTH) for r in sets.records_of(NORTH)]
        views = [
            stacks(encoder, museum(some), name, ("rgb",))["rgb"]
            for some, name in ((old, BANK), (new, NORTH))
        ]
        bank = museum(old) + museum(new)
        others = [r for r in new if r["kind"] != "naturalis"]
        # Vectors are refused below when a set has drifted, so records may be read unchecked.
        for name in (*listed, *outside):
            others += [r | dict(set=name) for r in sets.records_of(name)]
        for r in bank + others:
            r.setdefault("view", "below")
        whole = {
            (s, k): v["rgb"]
            for s in self.sets(bank + others)
            for k, v in vectors(encoder, s).items()
        }
        near = {}
        for s in self.sets([r for r in bank + others if r["view"] in close]):
            near |= {(s, k): [v[m] for m in ENDS] for k, v in vectors(encoder, s, True).items()}
        self.views = np.concatenate(views)
        if "below" in close:
            pairs = [np.array(near[r["set"], r["key"]])[:, None] for r in bank]
            self.views = np.stack(
                [worlds.blend(v, e) for v, e in zip(self.views, pairs, strict=True)]
            )
        self.names = np.array(sorted(names))
        inside = np.array([r["label"] in names for r in bank])
        self.views = self.views[inside]
        self.rows = [r for r in bank + others if r["label"] in names]
        self.strangers = [r for r in others if r["label"] not in names]

        def vector(r):
            k = r["set"], r["key"]
            return (
                worlds.blend(whole[k], near[k])
                if r["view"] in close
                else unit(np.array(whole[k]))
            )

        self.x = np.array([vector(r) for r in self.rows], np.float32)
        size = self.x.shape[1]
        self.stranger_x = np.array([vector(r) for r in self.strangers], np.float32).reshape(
            -1, size
        )
        self.labels, self.sides = (
            np.array([r[k] for r in self.rows]) for k in ("label", "view")
        )
        self.worlds = np.array([world(r) for r in self.rows])
        self.skulls = np.array([skull(r) for r in self.rows])
        self.rendered = np.arange(len(self.views))
        # Naturalis only teaches. Every other skull is tested once.
        self.folds = np.array([-1 if r["kind"] == "naturalis" else fold(r) for r in self.rows])

    @staticmethod
    def sets(rows):
        return sorted({r["set"] for r in rows})


def genus_fold(label):
    return int(digest("E015:" + label.split()[0]), 16) % FOLDS


def style(x, classes, rendered, views, moved, shrinkage):
    """Centre and matrix that scale down light, ground and differences inside a class.

    moved holds renderings of the same skulls and describes light and ground for every side.
    """
    drift = (moved - moved.mean(1, keepdims=True)).reshape(-1, moved.shape[-1])
    total = drift.T @ drift / (len(drift) - len(moved))
    x = x.copy()
    x[rendered] = unit(views.mean(1))
    bench, parts, centres = np.zeros(len(x), bool), [], []
    bench[rendered] = True
    for k in np.unique(classes):
        mine = [x[(classes == k) & bench], x[(classes == k) & ~bench]]
        both = np.concatenate(mine)
        weight = np.concatenate([np.full(len(p), 1 / max(len(p), 1)) for p in mine])
        weight /= weight.sum()
        gap = (both - weight @ both) * np.sqrt(weight)[:, None]
        parts.append(gap.T @ gap * len(both) / max(len(both) - 1, 1))
        centres.append((mine[0] if len(mine[0]) else mine[1]).mean(0))
    total = total + np.mean(parts, 0)
    size = len(total)
    total = (1 - shrinkage) * total + shrinkage * np.trace(total) / size * np.eye(size)
    values, axes = np.linalg.eigh(total)
    return np.mean(centres, 0), (axes / np.sqrt(values)) @ axes.T


def averages(z, labels, places, sides, pooled, finds=None):
    """Directions by species, or by species and side, from style-free vectors.

    A cell is one species in one world from one side. Missing cells are borrowed by adding the mean
    shift between two cells, taken over species with at least three skulls in both, as in E014.
    Worlds count equally unless finds states the share of photographs by finders.
    """
    spots = sorted(set(zip(places.tolist(), sides.tolist(), strict=True)))
    names = np.unique(labels)
    cell, count = {}, {}
    for k in names:
        for p in spots:
            mine = (labels == k) & (places == p[0]) & (sides == p[1])
            if mine.any():
                cell[k, p], count[k, p] = z[mine].mean(0), int(mine.sum())
    shift = {}
    for a in spots:
        for b in spots:
            both = [
                k for k in names if min(count.get((k, p), 0) for p in (a, b)) >= worlds.SHARED
            ]
            if a != b and both:
                shift[a, b] = np.mean([cell[k, b] - cell[k, a] for k in both], 0)
    out = {}
    for k in names:
        full = {p: cell[k, p] for p in spots if (k, p) in cell}
        for p in spots:
            known = [
                cell[k, a] + shift[a, p] for a in spots if (k, a) in cell and (a, p) in shift
            ]
            if p not in full and known:
                full[p] = np.mean(known, 0)
        for s in ("any",) if pooled else SIDES:
            mine = {p: v for p, v in full.items() if pooled or p[1] == s}
            if mine:
                weight = shares([p[0] for p in mine], finds)
                out[k, s] = weight @ np.stack(list(mine.values()))
    keys = sorted(out)
    return keys, unit(np.stack([out[k] for k in keys]))


def shares(places, finds=None):
    """How much each cell counts. Finds get the stated share and the other worlds the rest."""
    own = np.array([p == "finds" for p in places])
    if finds is None or own.all() or not own.any():
        return np.full(len(own), 1 / len(own))
    return np.where(own, finds / own.sum(), (1 - finds) / (~own).sum())


def prepare(data, train, by="side", shrinkage=0.6, extra=None):
    """Style-free training vectors and one direction per "side" of a species or per "species".

    train marks photographs, extra marks the strangers that teach another mammal.
    """
    extra = np.zeros(len(data.strangers), bool) if extra is None else extra
    taught = [r for r, e in zip(data.strangers, extra, strict=True) if e]
    x = np.concatenate([data.x[train], data.stranger_x[extra]])
    labels = np.array([*data.labels[train], *(r["label"] for r in taught)])
    sides = np.array([*data.sides[train], *(r["view"] for r in taught)])
    places = np.array([*data.worlds[train], *(world(r) for r in taught)])
    rendered = np.arange(train[data.rendered].sum())
    views = data.views[train[data.rendered]]
    classes = np.char.add(np.char.add(labels, ":"), sides) if by == "side" else labels
    model = style(x, classes, rendered, views, data.views, shrinkage)
    z = whiten.apply(model, x)
    if len(rendered):
        flat = whiten.apply(model, views.reshape(-1, views.shape[-1]))
        z[rendered] = flat.reshape(views.shape).mean(1)
    keys, directions = averages(z, labels, places, sides, by == "species")
    own = [(k, s if by == "side" else "any") for k, s in zip(labels, sides, strict=True)]
    spots = np.char.add(np.char.add(places, ":"), sides) if by == "species" else places
    fitted = dict(style=model, keys=keys, directions=directions, offsets=0.0)
    return fitted | dict(z=z, own=own, spots=spots)


def layered(ready, amount, sharp=16.0, weight=None):
    """The same after training a correction that is pulled back to the averages.

    amount is the strength of that pull, one for all or one per direction.
    """
    at = {k: i for i, k in enumerate(ready["keys"])}
    target = np.array([at[k] for k in ready["own"]])
    if weight is None:
        weight = layer.balanced(["|".join(k) for k in ready["own"]], ready["spots"])
    w, b = layer.train(ready["z"], target, weight, sharp * ready["directions"], amount)
    return ready | dict(directions=w / sharp, offsets=b / sharp)


def fit(data, train, by="side", shrinkage=0.6, extra=None, amount=None, sharp=16.0):
    """Everything needed to score a photograph, with a trained layer when an amount is given."""
    ready = prepare(data, train, by, shrinkage, extra)
    return ready if amount is None else layered(ready, amount, sharp)


def reweigh(ready, finds):
    """The averages again, with a stated share for photographs by finders."""
    labels, sides = (np.array([k[i] for k in ready["own"]]) for i in (0, 1))
    keys, directions = averages(ready["z"], labels, ready["spots"], sides, False, finds)
    return ready | dict(keys=keys, directions=directions.astype(np.float32))


def examples(ready, finds=None):
    """Example weights with species and sides equal, and the stated share for finds inside them."""
    own = np.array(["|".join(k) for k in ready["own"]])
    weight = np.zeros(len(own))
    for k in np.unique(own):
        here = np.unique(ready["spots"][own == k])
        for p, share in zip(here, shares(here, finds), strict=True):
            mine = (own == k) & (ready["spots"] == p)
            weight[mine] = share / mine.sum()
    return weight / weight.sum()


def pull(ready, amount, common=100, most=0.003):
    """Strength of the pull to the average for every direction, weaker the more photographs it has.

    amount belongs to a direction with a hundred photographs.
    """
    count = Counter(ready["own"])
    return np.array([min(amount * common / max(count[k], 1), most) for k in ready["keys"]])


def split(ready, first, group, finds, amount, sharp=16.0):
    """A second layer that only divides one group of relatives among themselves."""
    at = [i for i, k in enumerate(ready["keys"]) if k[0] in group]
    mine = np.array([k[0] in group for k in ready["own"]])
    small = dict(keys=[ready["keys"][i] for i in at], directions=ready["directions"][at])
    small |= dict(z=ready["z"][mine], spots=ready["spots"][mine])
    small |= dict(own=[k for k, m in zip(ready["own"], mine, strict=True) if m])
    inner = layered(small, amount, sharp, examples(small, finds))
    second = dict(within=inner["directions"], within_offsets=inner["offsets"])
    return first | second | dict(group=np.array(at), blend=sharp)


def adopted(ready, setting, group, sharp=16.0):
    """The fit frozen in E016. setting holds finds, pull and split, group the relatives to divide."""
    ready = reweigh(ready, setting["finds"])
    weight = examples(ready, setting["finds"])
    first = layered(ready, pull(ready, setting["pull"]), sharp, weight)
    return split(ready, first, group, setting["finds"], setting["split"], sharp)


def compare(fitted, z):
    """Similarities of style-free vectors, on the path that the shipped identifier takes."""
    return worlds.compare(fitted, z)


def scores(fitted, x):
    return compare(fitted, whiten.apply(fitted["style"], x))


def export(fitted):
    """The arrays that skullid.identify stores, without anything that names a photograph."""
    keep = ("directions", "offsets", "within", "within_offsets", "group", "blend")
    out = {k: fitted[k] for k in keep if k in fitted}
    out |= dict(centre=fitted["style"][0], matrix=fitted["style"][1])
    out["names"] = np.array([k for k, _ in fitted["keys"]])
    return out | dict(sides=np.array([s for _, s in fitted["keys"]]))


def lump(found, groups, sharp=16.0):
    """One score per group of columns, so that the shares inside a group add up."""
    out = np.full((len(found), len(groups)), -9.0)
    for i, mine in enumerate(groups):
        if len(mine):
            out[:, i] = worlds.added(found[:, mine], sharp)
    return out


def by_species(fitted, found, names, side=None, sharp=16.0):
    """Scores of the listed names, all sides together or for one stated side."""
    keys = fitted["keys"]
    where = lambda n: [i for i, (k, s) in enumerate(keys) if k == n and s in (side or s, "any")]  # noqa: E731
    return lump(found, [where(n) for n in names], sharp)


def by_side(fitted, found, sharp=16.0):
    """Which side a photograph shows, judged by the same directions."""
    groups = [[i for i, (_, s) in enumerate(fitted["keys"]) if s == v] for v in SIDES]
    return np.array(SIDES)[lump(found, groups, sharp).argmax(1)]


def beyond(fitted, found, names, sharp=16.0):
    """One score for everything that is known and not listed."""
    known = set(names)
    return lump(
        found, [[i for i, (k, _) in enumerate(fitted["keys"]) if k not in known]], sharp
    )[:, 0]


def finds(data, side):
    """Rows of finds that count for one view."""
    return np.flatnonzero((data.worlds == "finds") & (data.sides == side))


def enough(data, side, least=FEW):
    count = Counter(data.labels[finds(data, side)])
    return {k for k, n in count.items() if n >= least}
