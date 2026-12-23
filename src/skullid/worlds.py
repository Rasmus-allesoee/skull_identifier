"""The recipe frozen in E013, on plain arrays.

Photographs come from different worlds, such as one museum or many finders. Directions in
which skulls of one species differ between photographs are scaled down. Each species is then
the average of the worlds it was photographed in, so a well covered world cannot dominate.
"""

import numpy as np

from skullid import whiten
from skullid.whiten import unit

MODES = ("frozen", "finds only", "borrowed")
ENOUGH = 5  # finds that can stand for a species on their own
SHARED = 3  # skulls per world before a species helps to estimate the shift between worlds
CLOSE = 0.5  # weight of a close-up next to the whole skull


def blend(whole, ends):
    """One vector per skull from the whole crop and its two close-ups."""
    return unit(unit(np.asarray(whole)) + CLOSE * sum(unit(np.asarray(e)) for e in ends))


def scatter(x, labels, rendered, views):
    """Style from renderings of one skull and from real skulls of one species.

    rendered holds the rows of x that also have renderings, views is rows x pictures x
    features with the photograph first. Returns the scatter and the centre of all species.
    """
    skulls = unit(views.mean(1))
    moved = (views - views.mean(1, keepdims=True)).reshape(-1, views.shape[-1])
    total = moved.T @ moved / (len(moved) - len(skulls))
    inside, outside = labels[rendered], np.setdiff1d(np.arange(len(x)), rendered)
    parts, centres = [], []
    for k in np.unique(labels):
        mine = [skulls[inside == k], x[outside][labels[outside] == k]]
        both = np.concatenate(mine)
        # Rendered museum skulls and all others count equally, whatever their number.
        weight = np.concatenate([np.full(len(p), 1 / max(len(p), 1)) for p in mine])
        weight /= weight.sum()
        gap = (both - weight @ both) * np.sqrt(weight)[:, None]
        parts.append(gap.T @ gap * len(both) / max(len(both) - 1, 1))
        centres.append((mine[0] if len(mine[0]) else mine[1]).mean(0))
    return total + np.mean(parts, 0), np.mean(centres, 0)


def transform(x, labels, rendered, views, shrinkage):
    """Centre and matrix that scale style down."""
    total, centre = scatter(x, labels, rendered, views)
    size = len(total)
    total = (1 - shrinkage) * total + shrinkage * np.trace(total) / size * np.eye(size)
    values, axes = np.linalg.eigh(total)
    return centre, (axes / np.sqrt(values)) @ axes.T


def averages(z, labels, worlds, mode="frozen"):
    """One direction per species from style-free vectors z. Returns names and directions."""
    if mode not in MODES:
        raise ValueError("Unknown mode")
    names, every = np.unique(labels), sorted(set(worlds))
    cell = {
        (k, w): z[(labels == k) & (worlds == w)].mean(0)
        for k in names
        for w in every
        if ((labels == k) & (worlds == w)).any()
    }
    count = {key: ((labels == key[0]) & (worlds == key[1])).sum() for key in cell}
    shift = {}
    if mode == "borrowed":
        for a in every:
            for b in every:
                both = [k for k in names if min(count.get((k, w), 0) for w in (a, b)) >= SHARED]
                if a != b and both:
                    shift[a, b] = np.mean([cell[k, b] - cell[k, a] for k in both], 0)
    out = []
    for k in names:
        mine = {w: cell[k, w] for w in every if (k, w) in cell}
        if mode == "finds only" and count.get((k, "finds"), 0) >= ENOUGH:
            mine = {"finds": mine["finds"]}
        seen = dict(mine)
        for w in every:
            known = [seen[a] + shift[a, w] for a in seen if (a, w) in shift]
            if mode == "borrowed" and (k, w) not in cell and known:
                mine[w] = np.mean(known, 0)
        out.append(np.mean(list(mine.values()), 0))
    return names, unit(np.stack(out))


def fit(x, labels, worlds, rendered, views, shrinkage, mode="frozen", model=None):
    """Everything needed to name a photograph: centre, matrix, names and directions."""
    model = model or transform(x, labels, rendered, views, shrinkage)
    z = whiten.apply(model, x)
    flat = whiten.apply(model, views.reshape(-1, views.shape[-1]))
    z[rendered] = flat.reshape(views.shape).mean(1)
    names, directions = averages(z, labels, worlds, mode)
    return dict(centre=model[0], matrix=model[1], names=names, directions=directions)


def added(scores, sharpness):
    """Several similarities as one, so that their probabilities add up. The last axis goes."""
    top = scores.max(-1, keepdims=True)
    return top[..., 0] + np.log(np.exp(sharpness * (scores - top)).sum(-1)) / sharpness


def compare(fitted, z):
    """Similarities of style-free vectors to every direction.

    A file may hold a second set of directions for one group of close relatives. The first set then
    decides how likely the group is as a whole, and the second one divides that among them.
    """
    found = z @ fitted["directions"].T + fitted.get("offsets", 0)
    if "within" in fitted:
        at, sharpness = np.asarray(fitted["group"], int), float(fitted["blend"])
        split = z @ fitted["within"].T + fitted["within_offsets"]
        gap = added(found[:, at], sharpness) - added(split, sharpness)
        found[:, at] = split + gap[:, None]
    return found


def scores(fitted, x):
    """Similarity of each photograph to each direction, in the order of names."""
    return compare(fitted, whiten.apply((fitted["centre"], fitted["matrix"]), x))
