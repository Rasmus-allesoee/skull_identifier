"""The recipe of E016 for hundreds of thousands of vectors, on a graphics card when there is one.

A class is one species seen from one side. Style is what differs inside a class, every class starts
as the average of its worlds and a trained layer is pulled back to those averages. Renderings of museum skulls
are not needed any more, since real photographs now show how light and ground vary. Same steps
and signs as skullbench.sides, so the result can be stored for skullid.identify.
"""

import numpy as np

from skullbench import sides
from skullid import worlds
from skullid.layer import LEAST

FINDS, PULL, COMMON, MOST = 0.5, 0.0001, 100, 0.003


def device():
    import torch

    return "cuda" if torch.cuda.is_available() else "cpu"


def tensor(x):
    import torch

    return torch.as_tensor(np.asarray(x), dtype=torch.float32, device=device())


def unit(x):
    return x / x.norm(dim=-1, keepdim=True).clamp_min(1e-9)


def codes(labels, views):
    """Class names and the class of every photograph."""
    own = np.char.add(
        np.char.add(np.asarray(labels).astype(str), "|"), np.asarray(views).astype(str)
    )
    names, at = np.unique(own, return_inverse=True)
    return [tuple(k.split("|")) for k in names], at


def balanced(at, places, trust, finds=FINDS):
    """Example weights with classes equal, finds at their share and trusted photographs heavier."""
    weight = np.zeros(len(at))
    spots, where = np.unique(places, return_inverse=True)
    cell = at * len(spots) + where
    total = np.bincount(cell, trust, minlength=(at.max() + 1) * len(spots)).reshape(
        -1, len(spots)
    )
    for c, row in enumerate(total):
        here = np.flatnonzero(row)
        if len(here):
            total[c, here] = row[here] / sides.shares(list(spots[here]), finds)
    weight = trust / total[at, where]
    return weight / weight.sum()


def apply(style, x):
    centre, matrix = style
    return unit((unit(x) - centre) @ matrix)


def style(x, at, weight, shrinkage):
    """Centre and matrix that scale down what differs between photographs of one class."""
    import torch

    x, at, w = unit(x), torch.as_tensor(at, device=x.device), tensor(weight)
    size = int(at.max()) + 1
    share = torch.zeros(size, device=x.device).index_add_(0, at, w)
    means = torch.zeros(size, x.shape[1], device=x.device).index_add_(0, at, x * w[:, None])
    means = means / share[:, None]
    gap = (x - means[at]) * w.sqrt()[:, None]
    # Single photographs differ from nothing, so classes count by what they can show.
    count = torch.bincount(at, minlength=size).float()
    gap = gap * (count / (count - 1).clamp_min(1)).sqrt()[at][:, None]
    total = (gap[count[at] > 1].T @ gap[count[at] > 1]).double()
    n = len(total)
    total = (1 - shrinkage) * total + shrinkage * torch.trace(total) / n * torch.eye(
        n, device=x.device
    )
    values, axes = torch.linalg.eigh(total)
    matrix = (axes / values.sqrt()) @ axes.T
    return means.mean(0), (matrix / matrix.norm()).float()


def odds(target, places, weight, size, strength=1.0, least=-30.0):
    """How common each class is among photographs of the same kind, as a log per row and class.

    A find of a mink says nothing about whether a find can be a stoat, when stoats are only in museums. Added to the
    scores while a layer learns, this explains the shortage, so the scores themselves do not have to.
    """
    spots, where = np.unique(places, return_inverse=True)
    mass = np.zeros((len(spots), size))
    np.add.at(mass, (where, target), weight)
    with np.errstate(divide="ignore"):
        logs = np.log(mass / mass.max(1, keepdims=True))
    return where, np.maximum(strength * logs, least)


def train(z, target, weight, start, amount, rounds=300, tolerance=1e-5, prior=None):
    """skullid.layer.train on the graphics card. prior holds what odds() found."""
    import torch

    weight = tensor(weight)[:, None]
    target = torch.as_tensor(target, device=z.device)
    probe = torch.ones(z.shape[1], device=z.device) / z.shape[1] ** 0.5
    for _ in range(20):
        probe = z.T @ (weight[:, 0] * (z @ probe))
        size = float(probe.norm())
        probe /= size
    amount = tensor(amount)[:, None]
    if prior is not None:
        known = torch.as_tensor(prior[0], device=z.device), tensor(prior[1])
    rate = 1 / (0.5 * (size + 1) + float(amount.max()))
    w, b = start.clone(), torch.zeros(len(start), device=z.device)
    ahead, above, speed, line = w, b, 1.0, torch.arange(len(z), device=z.device)
    for done in range(rounds):
        gap = z @ ahead.T + above
        if prior is not None:
            gap += known[1][known[0]]
        gap = gap.softmax(1)
        gap[line, target] -= 1
        gap *= weight
        new = ahead - rate * (gap.T @ z + amount * (ahead - start))
        low = above - rate * gap.sum(0)
        faster = (1 + (1 + 4 * speed**2) ** 0.5) / 2
        push = (speed - 1) / faster
        moved = float((new - w).abs().max())
        ahead, above = new + push * (new - w), low + push * (low - b)
        w, b, speed = new, low, faster
        if done >= LEAST and moved < tolerance * max(float(w.abs().max()), 1e-9):
            break
    return w, b


def fit(
    x, labels, views, places, trust=None, shrinkage=0.6, pull=PULL, finds=FINDS, sharp=16.0, prior=0.0
):  # fmt: skip
    """Everything needed to name a photograph, from vectors and what is known about them."""
    x, places = tensor(x), np.asarray(places).astype(str)
    trust = np.ones(len(x)) if trust is None else np.asarray(trust, float)
    keys, at = codes(labels, views)
    weight = balanced(at, places, trust, finds)
    model = style(x, at, weight, shrinkage)
    z = apply(model, x)
    found, start = sides.averages(
        z.cpu().numpy(), np.asarray(labels), places, np.asarray(views), False, finds
    )
    # Sides that nobody photographed are borrowed, as before. They start and stay an estimate.
    order = {k: i for i, k in enumerate(found)}
    target = np.array([order[k] for k in keys])[at]
    count = np.bincount(target, trust, minlength=len(found))
    amount = np.minimum(pull * COMMON / np.maximum(count, 1), MOST)
    known = odds(target, places == "finds", weight, len(found), prior) if prior else None
    w, b = train(z, target, weight, sharp * tensor(start), amount, prior=known)
    return dict(style=model, keys=found, directions=w / sharp, offsets=b / sharp)


def scores(fitted, x):
    """Similarity of each photograph to each class, as numpy."""
    z = apply(fitted["style"], tensor(x))
    return (z @ fitted["directions"].T + fitted["offsets"]).cpu().numpy()


def named(fitted, found, names, sharp=16.0):
    """One score per listed name with all sides added up, and one for every other mammal."""
    keys = [k for k, _ in fitted["keys"]]
    out = [
        worlds.added(found[:, [i for i, k in enumerate(keys) if k == n]], sharp) for n in names
    ]
    rest = [i for i, k in enumerate(keys) if k not in set(names)]
    other = worlds.added(found[:, rest], sharp) if rest else np.full(len(found), -9.0)
    return np.stack(out, 1), other


def share(rows, most, without=(), seed=0):
    """True for rows to use. At most so many teach per species, side and world, and all others stay.

    without names worlds whose unreviewed photographs do not teach, to see what a source is worth.
    """
    count, keep = {}, np.zeros(len(rows), bool)
    for i in np.random.default_rng(seed).permutation(len(rows)):
        r = rows[i]
        if r["role"] != "teach":
            keep[i] = True
        elif r["world"] not in without or r["reviewed"] == "1":
            k = r["label"], r["view"], r["world"]
            count[k] = count.get(k, 0) + 1
            keep[i] = count[k] <= most
    return keep


def tally(truth, views, guess, families, few=5):
    """Mean species recall per view over species with enough photographs, and their mean."""
    truth, views, guess = (np.asarray(a).astype(str) for a in (truth, views, guess))
    out = {}
    for v in sides.SIDES:
        right, kin = [], []
        for k in np.unique(truth[views == v]):
            mine = (truth == k) & (views == v)
            if mine.sum() >= few:
                right.append((guess[mine] == k).mean())
                kin.append(np.mean([families[g] == families[k] for g in guess[mine]]))
        out[v], out[v + " family"] = float(np.mean(right)), float(np.mean(kin))
    out["mean"] = float(np.mean([out[v] for v in sides.SIDES]))
    out["family"] = float(np.mean([out[v + " family"] for v in sides.SIDES]))
    out["right"] = int((truth == guess).sum())
    return out


def refusal(inside, other, theirs, off, cost=0.1):
    """Share of strangers refused when so many listed photographs are turned away."""
    margin = np.quantile(other - inside.max(1), 1 - cost)
    return dict(margin=float(margin), refused=float((off - theirs.max(1) > margin).mean()))
