"""One locked test, once. Every arm names each locked photograph, then each pair of sides of one skull."""

import math
import subprocess
from collections import defaultdict
from itertools import combinations

from skullid.identify import answer
from skullid.species import SPECIES, family


def committed(path):
    """The freeze must be in Git, unchanged, before anything is scored."""
    clean = subprocess.run(["git", "diff", "--quiet", "HEAD", "--", str(path)]).returncode == 0
    known = subprocess.run(
        ["git", "ls-files", "--error-unmatch", str(path)], capture_output=True
    )
    return clean and known.returncode == 0


def verdict(found, truth):
    """What an answer says about one skull, in a form that a table can hold."""
    guess, share = found.species[0]
    listed = truth in SPECIES
    row = dict(truth=truth, guess=guess, hit=int(guess == truth), listed=int(listed))
    row |= dict(
        family=int(listed and family(guess) == family(truth)), second=found.species[1][0]
    )
    return row | dict(
        share=round(share, 4), other=round(found.other, 4), named=int(found.listed)
    )


def wilson(hits, n, z=1.96):
    middle = (hits + z * z / 2) / (n + z * z)
    half = z * math.sqrt(hits * (n - hits) / n + z * z / 4) / (n + z * z)
    return middle - half, middle + half


def answers(models, held):
    """Two tables, one row per photograph and one per pair of sides of a skull.

    models holds (fitted, settings, {at: vector}) per arm. held holds rows per set with at, key or skull, view, quality and label.
    """
    one, joint = [], []
    for name, rows in held.items():
        skulls = defaultdict(list)
        for i, r in enumerate(rows):
            skulls[r["skull"]].append(i)
        for who, (model, how, x) in models.items():
            taught = set(map(str, model["names"]))
            for r in rows:
                row = dict(arm=who, set=name, at=r["at"].split("/")[-1], skull=r["skull"])
                row |= dict(view=r["view"], quality=r["quality"])
                row |= verdict(answer(model, how, x[r["at"]]), r["label"])
                one.append(row | dict(taught=int(r["label"] in taught)))
            for at in skulls.values():
                for some in combinations(at, 2):
                    a, b = (rows[i] for i in some)
                    if a["view"] != b["view"]:
                        views = f"{a['view']} + {b['view']}"
                        row = dict(arm=who, set=name, skull=a["skull"], views=views)
                        found = answer(model, how, [x[a["at"]], x[b["at"]]])
                        joint.append(row | verdict(found, a["label"]))
    return one, joint
