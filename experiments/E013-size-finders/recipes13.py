"""The recipes under test, as vectors for references and queries. Style is fitted on Naturalis."""

import numpy as np

from skullbench import sets
from skullbench.features import BANK, CONFIRM, FRESH, PANEL, vectors
from skullbench.style import choose, stacks, suppressed

FAMILY = {
    "Callosciurus notatus": "squirrels",
    "Martes foina": "mustelids",
    "Martes martes": "mustelids",
    "Mustela nivalis": "mustelids",
    "Myotis mystacinus": "bats",
    "Pipistrellus pipistrellus": "bats",
    "Plecotus auritus": "bats",
    "Sciurus vulgaris": "squirrels",
    "Sundasciurus tenuis": "squirrels",
    "Vulpes vulpes": "dogs",
}
FOX = "Vulpes vulpes"
RECIPES = {
    "reference": dict(encoder="dinov2-s", input="rgb", suppressed=False),
    "plain": dict(encoder="bioclip2", input="rgb", suppressed=False),
    "rgb": dict(encoder="bioclip2", input="rgb", suppressed=True),
    "black": dict(encoder="bioclip2", input="black", suppressed=True),
}


def records():
    """Naturalis references, then every skull outside it with the set it came from."""
    bank = sets.load(BANK)[0]
    others = []
    for name in (PANEL, CONFIRM, FRESH):
        others += [r | dict(set=name) for r in sets.load(name)[0]]
    return bank, others


def shrinkage(recipe, bank):
    views = stacks(recipe["encoder"], bank)[recipe["input"]]
    return choose(bank, views, np.array([r["label"] for r in bank]))[0]


def features(recipe, bank, others):
    """Unit vectors by key for one recipe."""
    encoder, m = recipe["encoder"], recipe["input"]
    plain = {k: v[m] for n in (PANEL, CONFIRM, FRESH) for k, v in vectors(encoder, n).items()}
    if not recipe["suppressed"]:
        return {k: v[m] for k, v in vectors(encoder, BANK).items()} | plain
    labels = np.array([r["label"] for r in bank])
    views = stacks(encoder, bank)[m]
    return suppressed(bank, others, views, plain, labels, shrinkage(recipe, bank))


def cosines(train, test, lookup):
    """Similarity of each tested skull to the mean direction of every species."""
    names = sorted({r["label"] for r in train})
    unit = lambda a: a / np.linalg.norm(a, axis=-1, keepdims=True)  # noqa: E731
    centres = [
        unit(unit(np.array([lookup[r["key"]] for r in train if r["label"] == k])).mean(0))
        for k in names
    ]
    scores = unit(np.array([lookup[r["key"]] for r in test])) @ np.stack(centres).T
    return [dict(zip(names, map(float, s), strict=True)) for s in scores]


def top(scores):
    return min(scores, key=lambda k: (-scores[k], k))
