"""The questions behind the main comparison, on development skulls only.

choose16.py ready [--close=VIEWS] | names | subsets | foxes | sources | second | free | mixed | strangers | settle | length [--write]. ready fits every fold once and keeps
its style-free vectors, so the rest only trains small layers.
"""

import json
import pickle
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from mix16 import AMOUNT, NEW, RESULTS, SHARP, THIRTY, kin, line, photos, recall, show

from skullbench import sides
from skullbench.common import write
from skullbench.sides import SIDES
from skullid import layer, whiten

CACHE = Path("runs/E016/ready")
# Fallow deer has too few finds. Goat has enough, but the old names lose too much with it.
FOUR = tuple(sorted({*THIRTY, *(k for k in NEW if k != "Dama dama")}))
NAMES = tuple(k for k in FOUR if k != "Capra hircus")
DOGS = ("Vulpes vulpes", "Canis familiaris", "Nyctereutes procyonoides")


def fold_of(data, n, teach):
    """One fold: what teaches, what is tested, and the strangers met with and without their genus."""
    theirs = np.array([sides.fold(r) for r in data.strangers], int)
    genus = np.array([sides.genus_fold(r["label"]) for r in data.strangers], int)
    extra = (theirs != n) & (genus != n) & teach
    ready = sides.prepare(data, data.folds != n, "side", extra=extra)
    test, met = np.flatnonzero(data.folds == n), np.flatnonzero((theirs == n) | (genus == n))
    ready |= dict(test=test, met=met, taught=genus[met] != n)
    ready |= dict(new=whiten.apply(ready["style"], data.x[test]))
    ready |= dict(other=whiten.apply(ready["style"], data.stranger_x[met]))
    return {k: v.astype(np.float32) if k in ("z", "new", "other") else v for k, v in ready.items()}


def folds(name):
    for n in range(sides.FOLDS):
        with (CACHE / f"{name}-{n}.pkl").open("rb") as h:
            yield pickle.load(h)


def score(ready, names, side=None):
    """Listed scores and the outside share of the tested skulls and the strangers of one fold."""
    out = []
    for z in (ready["new"], ready["other"]):
        found = sides.compare(ready, z)
        out.append((sides.by_species(ready, found, names, side), sides.beyond(ready, found, names)))
    return out


def held(data, name, change):
    """Out-of-fold scores after change(ready) has trained something on each fold."""
    names = data.names
    inside, away = np.full((len(data.rows), len(names)), np.nan), np.full(len(data.rows), -9.0)
    met = []
    for ready in folds(name):
        (a, b), (c, d) = score(change(ready), names)
        inside[ready["test"]], away[ready["test"]] = a, b
        for i, taught, s, t in zip(ready["met"], ready["taught"], c, d, strict=True):
            r = data.strangers[i]
            met.append(dict(row=int(i), label=r["label"], view=r["view"], taught=bool(taught), scores=s, beyond=t))
    return inside, away, met


def plain(ready):
    return ready


def trained(amount=AMOUNT, power=1.0):
    """The layer of E015. power below one lets well covered species count more."""

    def change(ready):
        own = ["|".join(k) for k in ready["own"]]
        weight = layer.balanced(own, ready["spots"])
        if power != 1:
            count = Counter(own)
            weight = weight * np.array([count[k] ** (1 - power) for k in own])
            weight /= weight.sum()
        return sides.layered(ready, amount, SHARP, weight)

    return change


def clusters(z, k, rounds=20, seed=0):
    """Plain k-means on unit vectors, started far apart."""
    rng = np.random.default_rng(seed)
    centre = z[[rng.integers(len(z))]]
    while len(centre) < k:
        centre = np.r_[centre, z[[np.argmin((z @ centre.T).max(1))]]]
    for _ in range(rounds):
        near = (z @ centre.T).argmax(1)
        centre = np.stack([z[near == i].mean(0) if (near == i).any() else centre[i] for i in range(k)])
        centre /= np.linalg.norm(centre, axis=1, keepdims=True)
    return near


def several(k, least, amount=AMOUNT):
    """Well covered species get several averages per side, whose shares add up."""

    def change(ready):
        own, keys = list(ready["own"]), list(ready["keys"])
        directions = [d for d in ready["directions"]]
        for key in list(keys):
            mine = np.array([o == key for o in ready["own"]])
            if mine.sum() < least:
                continue
            at = np.flatnonzero(mine)
            near = clusters(ready["z"][at], k)
            for i, c in zip(at, near, strict=True):
                own[i] = (key[0], key[1], int(c))
            base = directions[keys.index(key)]
            whole = ready["z"][at].mean(0)
            for c in range(k):
                # Each part keeps the balance between worlds that the species average had.
                part = base + ready["z"][at][near == c].mean(0) - whole
                keys.append((key[0], key[1], c))
                directions.append(part / np.linalg.norm(part))
            gone = keys.index(key)
            keys.pop(gone), directions.pop(gone)
        order = sorted(range(len(keys)), key=lambda i: tuple(map(str, keys[i])))
        new = ready | dict(keys=[keys[i] for i in order], own=own)
        new |= dict(directions=np.stack([directions[i] for i in order]).astype(np.float32))
        if amount is not None:
            weight = layer.balanced(["|".join(o[:2]) for o in own], ready["spots"])
            new = sides.layered(new, amount, SHARP, weight)
        return new | dict(keys=[k[:2] for k in new["keys"]])

    return change


def relatives(amount, inner):
    """The layer, then a second one inside the family of dogs that only splits their share."""

    def change(ready):
        first = trained(amount)(ready)
        mine = np.array([k[0] in DOGS for k in ready["own"]])
        keys = [k for k in ready["keys"] if k[0] in DOGS]
        at = [ready["keys"].index(k) for k in keys]
        small = dict(keys=keys, directions=ready["directions"][at], z=ready["z"][mine])
        small |= dict(own=[k for k, m in zip(ready["own"], mine, strict=True) if m])
        small |= dict(spots=ready["spots"][mine])
        inside = sides.layered(small, inner)
        new = {}
        for part in ("new", "other"):
            whole = ready[part] @ first["directions"].T + first["offsets"]
            split = ready[part] @ inside["directions"].T + inside["offsets"]
            total = sides.lump(whole, [at])[:, 0] - sides.lump(split, [list(range(len(at)))])[:, 0]
            whole[:, at] = split + total[:, None]
            new[part] = whole
        size = len(ready["keys"])
        # The scores are ready, so the directions only pass them on.
        return first | new | dict(directions=np.eye(size), offsets=0.0)

    return change


def weighed(finds, amount=AMOUNT):
    """Finds get a fixed share in every species average and in the training of the layer."""

    def change(ready):
        new = sides.reweigh(ready, finds)
        return new if amount is None else weighed_layer(new, amount, finds)

    return change


def weighed_layer(ready, amount, finds):
    return sides.layered(ready, amount, SHARP, sides.examples(ready, finds))


def families(ready):
    """Columns of every family that has more than one species, and who is in it."""
    groups = defaultdict(list)
    for i, k in enumerate(ready["keys"]):
        if k[0] in NAMES or k[0] in FOUR:
            groups[kin(k[0])].append(i)
    return {f: at for f, at in groups.items() if len({ready["keys"][i][0] for i in at}) > 1}


def twice(inner, finds=None, first_layer=None, only=None, by_count=False):
    """The layer decides between families, then a second one inside each family between its species."""

    def change(ready):
        first = (first_layer or weighed(finds))(ready)
        labels = np.array([k[0] for k in ready["own"]])
        wholes = {p: ready[p] @ first["directions"].T + first["offsets"] for p in ("new", "other")}
        for name, at in families(first).items():
            if only and name not in only:
                continue
            species = {first["keys"][i][0] for i in at}
            mine = np.isin(labels, list(species))
            small = dict(keys=[first["keys"][i] for i in at], directions=ready["directions"][:0])
            small |= dict(z=ready["z"][mine], own=[k for k, m in zip(ready["own"], mine, strict=True) if m])
            small |= dict(spots=ready["spots"][mine])
            start = weighed(finds, None)(ready)
            where = [start["keys"].index(k) for k in small["keys"]]
            small["directions"] = start["directions"][where]
            strength = sides.pull(small, inner) if by_count else inner
            inside = weighed_layer(small, strength, finds)
            for p, whole in wholes.items():
                split = ready[p] @ inside["directions"].T + inside["offsets"]
                total = sides.lump(whole, [at])[:, 0] - sides.lump(split, [list(range(len(at)))])[:, 0]
                whole[:, at] = split + total[:, None]
        # The scores are ready, so the directions only pass them on.
        return first | wholes | dict(directions=np.eye(len(first["keys"])), offsets=0.0)

    return change


def counted(amount, finds=None):
    """One layer in which every direction is free to move as far as its number of photographs allows."""
    return lambda ready: weighed_layer(weighed(finds, None)(ready), sides.pull(ready, amount), finds)


def free(data):
    """The layer with a pull that follows the number of photographs."""
    table, start = [], time.time()
    for finds in (None, 0.5):
        for amount in (0.0003, 0.0001, 0.00003, 0.00001):
            inside, *_ = held(data, "final", counted(amount, finds))
            row = line(data, inside) | dict(museums=museum(data, inside))
            for r in confusion(data, inside):
                row[f"{r['truth'].split()[0]} {r['view']}"] = f"{r['hits']}/{r['finds']}"
            table.append(dict(finds_share=finds or "equal", at_hundred=amount) | row)
            show(f"{finds or 'equal'} {amount}", row, start)
    return {"counted-layer": table}


SETTING = dict(finds=0.5, pull=0.0001, split=0.0001)  # chosen in mixed


def chosen(ready):
    """The frozen fit: finds count for half, the pull follows the count, and dogs get a second layer."""
    return sides.adopted(ready, SETTING, DOGS, SHARP)


def mixed(data):
    """The two leads together: a pull that follows the count, and a second layer inside families."""
    table, start = [], time.time()
    dogs = {kin("Vulpes vulpes")}
    for finds in (None, 0.5):
        base = counted(0.0001, finds)
        ways = {f"dogs {a}": twice(a, finds, base, dogs) for a in (0.0003, 0.0001)}
        ways |= {f"every family by count {a}": twice(a, finds, base, by_count=True) for a in (0.0001, 0.00003)}
        for name, change in ways.items():
            inside, *_ = held(data, "final", change)
            row = line(data, inside) | dict(museums=museum(data, inside))
            for r in confusion(data, inside):
                row[f"{r['truth'].split()[0]} {r['view']}"] = f"{r['hits']}/{r['finds']}"
            table.append(dict(finds_share=finds or "equal", second=name) | row)
            show(f"{finds or 'equal'} {name}", row, start)
    return {"mixed-layers": table}


def second(data):
    """Second layers inside families, with and without more weight on finds."""
    table, start = [], time.time()
    for finds in (None, 0.7):
        for inner in (None, 0.0003, 0.0001, 0.00003):
            change = weighed(finds) if inner is None else twice(inner, finds)
            inside, *_ = held(data, "final", change)
            row = line(data, inside) | dict(museums=museum(data, inside))
            for r in confusion(data, inside):
                row[f"{r['truth'].split()[0]} {r['view']}"] = f"{r['hits']}/{r['finds']}"
            table.append(dict(finds_share=finds or "equal", inner=inner or "none") | row)
            show(f"{finds or 'equal'} {inner}", row, start)
    return {"second-layer": table}


def museum(data, scores):
    """Hits on skulls from small museums, which finds must not crowd out."""
    mine = np.flatnonzero(data.worlds == "museums")
    return f"{sum(data.names[int(np.argmax(scores[i]))] == data.labels[i] for i in mine)}/{len(mine)}"


def sources(data):
    """How much should photographs by finders count against museum photographs?"""
    table = []
    for share in (None, 0.5, 0.7, 0.9):
        for way, amount in (("averages", None), ("layer", AMOUNT)):
            inside, *_ = held(data, "final", weighed(share, amount))
            row = line(data, inside) | dict(museums=museum(data, inside))
            table.append(dict(finds_share=share or "equal", setting=way) | row)
            show(f"{share or 'equal'} {way}", row)
    return dict(sources=table)


def confusion(data, scores, labels=DOGS):
    """Who foxes, dogs and raccoon dogs are taken for, by view."""
    for side in SIDES:
        for k in labels:
            mine = [i for i in sides.finds(data, side) if data.labels[i] == k]
            got = Counter(data.names[int(np.argmax(scores[i]))] for i in mine)
            yield dict(view=side, truth=k, finds=len(mine), hits=got[k], taken_for=dict(got.most_common(4)))


def foxes(data):
    table = []
    ways = {"averages": plain, "layer": trained()}
    ways |= {f"layer, strength {a}": trained(a) for a in (0.001, 0.0001)}
    ways |= {f"layer, weights to the power {p}": trained(power=p) for p in (0.75, 0.5)}
    ways |= {f"{k} averages from {n} finds": several(k, n) for k, n in ((2, 30), (3, 30), (4, 40))}
    ways |= {f"family layer {a}": relatives(AMOUNT, a) for a in (0.001, 0.0003, 0.0001)}
    start = time.time()
    for name, change in ways.items():
        inside, *_ = held(data, "final", change)
        row = line(data, inside)
        for r in confusion(data, inside):
            row[f"{r['truth'].split()[0]} {r['view']}"] = f"{r['hits']}/{r['finds']}"
            if r["truth"] == "Vulpes vulpes" and name in ("averages", "layer"):
                print("  ", r["view"], r["taken_for"])
        table.append(dict(setting=name) | row)
        show(name, row, start)
    return dict(foxes=table)


def without(gone, change):
    """The same fold when some names were never added. Their photographs teach nothing."""

    def changed(ready):
        keep = np.array([k[0] not in gone for k in ready["own"]])
        at = [i for i, k in enumerate(ready["keys"]) if k[0] not in gone]
        new = dict(keys=[ready["keys"][i] for i in at], directions=ready["directions"][at])
        new |= dict(own=[k for k, m in zip(ready["own"], keep, strict=True) if m])
        return change(ready | new | dict(z=ready["z"][keep], spots=ready["spots"][keep]))

    return changed


def subsets(data):
    """Which of the new names can join without costing the old ones much."""
    new, table = [k for k in FOUR if k in NEW], []
    some = photos(names=FOUR)
    groups = [(), *((k,) for k in new), ("Alces alces", "Equus caballus"), ("Bos taurus", "Equus caballus")]
    groups += [("Alces alces", "Bos taurus", "Equus caballus"), tuple(new)]
    for group in groups:
        gone = set(new) - set(group)
        inside, *_ = held(some, "four", without(gone, trained()))
        row = line(some, inside, only=THIRTY)
        for k in group:
            for side in SIDES:
                hit, *_ = recall(some, inside, side)
                row[f"{k.split()[0]} {side}"] = f"{sum(hit[k])}/{len(hit[k])}"
        every = Counter(some.labels[i] for side in SIDES for i in sides.finds(some, side))
        hits = sum(row[f"{s}_hits"] for s in SIDES)
        row |= dict(finds=sum(n for k, n in every.items()), all_right=hits)
        table.append(dict(added=" + ".join(group) or "none") | row)
        show(" + ".join(group) or "none", row)
    fields = list(dict.fromkeys(k for r in table for k in r))
    return dict(subsets=[{k: r.get(k, "") for k in fields} for r in table])


def names(data):
    """Thirty names against more, always judged on the thirty."""
    table = []
    for group, listed in (("thirty", THIRTY), ("four", FOUR), ("final", NAMES)):
        some = data if group == "thirty" else photos(names=listed)
        for way, change in (("averages", plain), ("layer", trained())):
            inside, *_ = held(some, group, change)
            row = line(some, inside, only=THIRTY)
            table.append(dict(names=len(listed), setting=way) | row)
            show(f"{group} {way}", row)
            for side in SIDES if group != "thirty" else ():
                hit, kins, false = recall(some, inside, side)
                print("  ", side, {k: f"{sum(hit[k])}/{len(hit[k])} family {sum(kins[k])}" for k in NEW if k in hit},
                      "false", {k: false[k] for k in NEW if false[k]})
    return dict(names=table)


def even(flags, groups):
    groups = np.asarray(groups)
    return float(np.mean([flags[groups == k].mean() for k in np.unique(groups)])) if len(groups) else 0.0


def limit(values, groups, share):
    best = np.inf
    for v in np.sort(values)[::-1]:
        if even(values >= v, groups) > share:
            break
        best = v
    return float(best)


def gate(x, y, weight, amount=1.0):
    """Logistic regression on a handful of numbers. Returns a function that judges new ones."""
    centre, wide = x.mean(0), x.std(0) + 1e-9
    ready = lambda a: np.c_[(a - centre) / wide, np.ones(len(a))]  # noqa: E731
    x = ready(x)
    keep = amount * np.eye(x.shape[1])
    keep[-1, -1] = 1e-6
    b = np.zeros(x.shape[1])
    for _ in range(60):
        p = 1 / (1 + np.exp(-x @ b))
        step = np.linalg.solve((x.T * (weight * p * (1 - p) + 1e-9)) @ x + keep, x.T @ (weight * (p - y)) + keep @ b)
        b -= step
        if abs(step).max() < 1e-7:
            break
    return lambda a: ready(a) @ b


def signals(inside, away):
    """What a gate may look at: the outside share, the best fit, and the lead of the best name."""
    top = np.sort(inside, 1)
    return np.c_[away - top[:, -1], top[:, -1], top[:, -1] - top[:, -2]]


def strangers(data, group="final"):
    """Refusal by low similarity, by the outside class, and by a small gate that weighs both."""
    finds = np.flatnonzero(data.worlds == "finds")
    known = np.char.add(np.char.add(data.labels[finds], ":"), data.sides[finds])
    folds_of, table = data.folds[finds], []
    for way, change in (("averages", weighed(SETTING["finds"], None)), ("layers", chosen)):
        for teach in ("", "-taught"):
            inside, away, met = held(data, group + teach, change)
            mine = signals(inside[finds], away[finds])
            other = signals(np.array([r["scores"] for r in met]), np.array([r["beyond"] for r in met]))
            labels = np.array([r["label"] for r in met])
            views = np.array([r["view"] for r in met])
            taught = np.array([r["taught"] for r in met])
            ways = {"low similarity": (-mine[:, 1], -other[:, 1])}
            if teach:
                ways = {"another mammal": (mine[:, 0], other[:, 0])}
                theirs = np.array([sides.fold(data.strangers[r["row"]]) for r in met])
                genus = np.array([sides.genus_fold(r["label"]) for r in met])
                a, b = np.zeros(len(mine)), np.zeros(len(other))
                for n in range(sides.FOLDS):
                    seen, new = folds_of != n, (theirs != n) & (genus != n) & ~taught
                    x = np.r_[mine[seen], other[new]]
                    y = np.r_[np.zeros(seen.sum()), np.ones(new.sum())]
                    w = np.r_[weights(known[seen]), weights(labels[new])]
                    judge = gate(x, y, w * 500)
                    a[folds_of == n] = judge(mine[folds_of == n])
                    here = np.where(taught, theirs == n, genus == n)
                    b[here] = judge(other[here])
                ways["another mammal, gate"] = a, b
            for signal, (a, b) in ways.items():
                for share in (0.05, 0.1, 0.2):
                    cut = limit(a, known, share)
                    row = dict(setting=way, signal=signal, allowed=share, limit=cut)
                    row |= dict(turned_away=even(a >= cut, known), all_turned=int((a >= cut).sum()))
                    row |= dict(taught_caught=even((b >= cut)[taught], labels[taught]))
                    row |= dict(unknown_caught=even((b >= cut)[~taught], labels[~taught]))
                    for v in SIDES:
                        some = ~taught & (views == v)
                        row[f"unknown_{v}"] = even((b >= cut)[some], labels[some])
                    table.append(row)
                    if share == 0.1:
                        show(f"{way} {signal}", row)
    return dict(refusal=table)


def settle(data):
    """What the freeze still needs: the price of the outside class, certainty, and the margin."""
    from pairs16 import skulls
    from pairs16 import table as pair_table

    finds, out = np.flatnonzero(data.worlds == "finds"), {}
    for group in ("final", "final-taught"):
        inside, away, met = held(data, group, chosen)
        show(group, line(data, inside) | dict(museums=museum(data, inside)))
        out[group] = inside, away, met
        with (CACHE.parent / "scores" / f"chosen.{group}.pkl").open("wb") as h:
            pickle.dump(dict(free=inside, beyond=away, met=met), h)
    inside, away, met = out["final-taught"]
    known = np.char.add(np.char.add(data.labels[finds], ":"), data.sides[finds])
    column = {k: i for i, k in enumerate(data.names)}
    truth = np.array([column[k] for k in data.labels])

    def loss(scores, rows, sharp):
        p = np.exp(sharp * (scores - scores.max(1, keepdims=True)))
        p /= p.sum(1, keepdims=True)
        groups = data.labels[rows]
        part = -np.log(p[np.arange(len(rows)), truth[rows]].clip(1e-9))
        return float(np.mean([part[groups == k].mean() for k in np.unique(groups)]))

    grid = [8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 40]
    one = {s: round(loss(inside[finds], finds, s), 4) for s in grid}
    best = min(one, key=one.get)
    print("sharpness for one photograph", best, one)
    for n in (2, 3):
        rows, joint = [], []
        for v in skulls(data).values():
            if len(v) >= n:
                some = list(v.values())[:n]
                rows.append(some[0])
                joint.append(inside[some].mean(0))
        many = {s: round(loss(np.array(joint), np.array(rows), s), 4) for s in grid}
        s = min(many, key=many.get)
        print("sharpness for", n, "photographs", s, "power", round(np.log(s / best) / np.log(n), 2), many)
    top = inside[finds].max(1)
    cut = limit(away[finds] - top, known, 0.1)
    print("margin", -cut)
    p = np.exp(best * (inside[finds] - top[:, None]))
    share = p.max(1) / p.sum(1)
    right = inside[finds].argmax(1) == truth[finds]
    for low, high in ((0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01)):
        some = (share >= low) & (share < high)
        print(f"stated {share[some].mean():.2f} right {right[some].mean():.2f} of {some.sum()}")
    # Strangers photographed from several sides, judged together.
    for word, flag in (("taught", True), ("unknown", False)):
        groups = defaultdict(list)
        for r in met:
            if r["taught"] == flag:
                groups[sides.skull(data.strangers[r["row"]])].append(r)
        single, joined, labels = [], [], []
        for rows in groups.values():
            if len(rows) > 1:
                labels.append(rows[0]["label"])
                single.append(np.mean([r["beyond"] - r["scores"].max() >= cut for r in rows]))
                joined.append(np.mean([r["beyond"] for r in rows]) - np.mean([r["scores"] for r in rows], 0).max() >= cut)
        print("strangers with several views,", word, len(joined), f"one {np.mean(single):.2f} together {np.mean(joined):.2f}")
    detail = []
    for name in ("final", "final-taught"):
        for side in SIDES:
            hit, kins, false = recall(data, out[name][0], side)
            for k in sorted(hit):
                row = dict(setting="without outside class" if name == "final" else "with", view=side, species=k)
                row |= dict(finds=len(hit[k]), hits=sum(hit[k]), family_hits=sum(kins[k]), false_alarms=false[k])
                detail.append(row)
    pairs = pair_table(data.names, data.labels, inside, skulls(data))
    for r in pairs:
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in r.items()})
    return {"development": detail, "second-view-chosen": pairs}


def length(data):
    """Does a length still help the small mustelids? Measured museum skulls from below and the side."""
    from build16 import lengths

    from skullbench.common import digest, rows
    from skullid.evidence import ERROR, OTHER, length_terms

    small = ("Mustela nivalis", "Mustela erminea", "Mustela putorius")
    size = {r["key"]: float(r["length_mm"]) for r in rows("results/E014/lengths.csv")}
    measured = {data.skulls[i]: size[r["key"]] for i, r in enumerate(data.rows) if r["key"] in size}
    tested = [i for i, k in enumerate(data.skulls) if k in measured and data.labels[i] in small]
    for i in tested:  # Naturalis is never tested otherwise, so its skulls get folds of their own
        if data.folds[i] < 0:
            data.folds[i] = int(digest("E014:" + data.skulls[i]), 16) % sides.FOLDS
    inside, table, names = {}, [], list(data.names)
    for n in range(sides.FOLDS):
        mine = [i for i in tested if data.folds[i] == n]
        if mine:
            ready = sides.prepare(data, data.folds != n)
            found = sides.scores(sides.adopted(ready, SETTING, DOGS), data.x[mine])
            inside |= dict(zip(mine, sides.by_species(ready, found, names), strict=True))
    for i in tested:
        model, mm = lengths(data, data.skulls[i]), measured[data.skulls[i]]
        model["centres"].pop(OTHER)
        ways = dict(none=[None], exact=[mm], wrong=[1.5 * mm])
        ways["rough"] = [mm * np.exp(ERROR["rough"] * q) for q in np.linspace(-1.5, 1.5, 13)]
        for how, values in ways.items():
            hits = []
            for v in values:
                term = length_terms(model, v, "rough" if how == "rough" else "exact")
                score = 24.0 * inside[i] + (0 if term is None else np.log([term[k] for k in names]))
                hits.append(names[int(np.argmax(score))] == data.labels[i])
            row = dict(skull=data.rows[i]["key"], view=data.sides[i], world=data.worlds[i], truth=data.labels[i])
            table.append(row | dict(length=how, right=float(np.mean(hits))))
    for v in SIDES:
        some = [r for r in table if r["view"] == v]
        n = sum(r["length"] == "none" for r in some)
        print(v, n, {h: round(sum(r["right"] for r in some if r["length"] == h), 1) for h in ("none", "exact", "rough", "wrong")})
    return {"length-gain": table}


def weights(groups):
    count = Counter(groups)
    return np.array([1 / count[g] for g in groups]) / len(count)


if __name__ == "__main__":
    mode = sys.argv[1]
    close = next((tuple(filter(None, a.split("=")[1].split(","))) for a in sys.argv if a.startswith("--close=")), SIDES)
    start = time.time()
    if mode == "ready":
        CACHE.mkdir(parents=True, exist_ok=True)
        groups = (("thirty", THIRTY, False), ("four", FOUR, False), ("final", NAMES, False))
        for name, listed, teach in (*groups, ("final-taught", NAMES, True)):
            data = photos(names=listed, close=close)
            for n in range(sides.FOLDS):
                with (CACHE / f"{name}-{n}.pkl").open("wb") as h:
                    pickle.dump(fold_of(data, n, teach), h, protocol=5)
            print(name, len(data.rows), len(data.strangers), round(time.time() - start), "s", flush=True)
        (CACHE / "close.json").write_text(json.dumps(close))
        sys.exit()
    close = tuple(json.loads((CACHE / "close.json").read_text()))
    data = photos(names=THIRTY if mode in ("names", "subsets") else NAMES, close=close)
    for name, table in dict(
        names=names, subsets=subsets, foxes=foxes, sources=sources, second=second, free=free, mixed=mixed, strangers=strangers, settle=settle, length=length
    )[mode](data).items():
        if "--write" in sys.argv:
            RESULTS.mkdir(parents=True, exist_ok=True)
            write(RESULTS / f"{name}.csv", table)
