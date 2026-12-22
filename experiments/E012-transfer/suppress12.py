"""Third lever: whiten away style learned from synthetic renderings of Naturalis skulls."""

from collections import defaultdict
from statistics import mean

import numpy as np

from skullid import whiten

GRID = (0.01, 0.03, 0.1, 0.3, 0.6, 1.0)  # 1.0 only centres, so it is the control.


def prototypes(model, views, labels):
    """Whitened class centres from skulls averaged over their renderings."""
    skulls = whiten.apply(model, views.reshape(-1, views.shape[-1])).reshape(views.shape).mean(1)
    names = sorted(set(labels))
    return names, whiten.unit(np.stack([skulls[labels == k].mean(0) for k in names]))


def recall(train, test, views, labels, shrinkage):
    """Fit on some Naturalis skulls and name the photographs of others. Hits by species."""
    model = whiten.fit(views[train], labels[train], shrinkage)
    names, centres = prototypes(model, views[train], labels[train])
    guess = np.argmax(whiten.apply(model, views[test][:, 0]) @ centres.T, 1)
    return labels[test], np.array(names)[guess] == labels[test]


def macro(truth, hit):
    return float(mean(hit[truth == k].mean() for k in sorted(set(truth))))


def choose(bank, views, labels):
    """Shrinkage with the best mean transfer between RMNH and ZMA. Ties go to more."""
    where = np.array([r["collection"] for r in bank])
    pairs = (("RMNH", "ZMA"), ("ZMA", "RMNH"))
    table = {
        s: mean(macro(*recall(where == a, where == b, views, labels, s)) for a, b in pairs)
        for s in GRID
    }
    return max(GRID, key=lambda s: (round(table[s], 4), s)), table


def suppressed(bank, others, views, plain, labels, shrinkage):
    """Whitened vectors for references and for any other skulls, fitted on the bank alone."""
    model = whiten.fit(views, labels, shrinkage)
    refs = whiten.apply(model, views.reshape(-1, views.shape[-1])).reshape(views.shape).mean(1)
    fresh = whiten.apply(model, [plain[r["key"]] for r in others])
    keys = [r["key"] for r in bank + others]
    return dict(zip(keys, refs.tolist() + fresh.tolist(), strict=True))


def leave_one_out(views, labels, shrinkage):
    hits = defaultdict(list)
    index = np.arange(len(labels))
    for i in index:
        _, hit = recall(index != i, index == i, views, labels, shrinkage)
        hits[labels[i]].append(bool(hit[0]))
    return hits
