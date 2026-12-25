"""Words for a table of answers. Mean recall over species, its interval and a test on the photographs that changed."""

from collections import Counter, defaultdict
from math import comb

import numpy as np

from skullbench.sides import FEW, SIDES


def groups(table, field="hit"):
    """{species: list of 0 and 1}."""
    out = defaultdict(list)
    for r in table:
        out[r["truth"]].append(int(r[field]))
    return out


def mean_of(found, least=FEW):
    values = [np.mean(v) for v in found.values() if len(v) >= least]
    return float(np.mean(values)) if values else float("nan")


def interval(parts, rng, least=FEW, draws=4000):
    """Resample inside every species that counts, then average the views. Works on differences between two arms too."""
    held = [[np.array(v) for v in g.values() if len(v) >= least] for g in parts]
    held = [g for g in held if g]
    means = [
        np.mean([np.mean([rng.choice(v, len(v)).mean() for v in g]) for g in held])
        for _ in range(draws)
    ]
    return [float(v) for v in np.percentile(means, [2.5, 97.5])]


def sign(better, worse):
    """Two-sided sign test on the photographs that changed."""
    n, k = better + worse, max(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2**n) if n else 1.0


def certain(r):
    """Share of the best name among listed names only."""
    return float(r["share"]) / max(1 - float(r["other"]), 1e-9)


def headline(table, rng, last, bases):
    """Mean recall per set, side and arm. last is the arm that is compared with the bases."""
    out = []
    arms = list(dict.fromkeys(r["arm"] for r in table))
    for part in dict.fromkeys(r["part"] for r in table):
        held = {
            a: {
                r["at"]: r
                for r in table
                if r["arm"] == a and r["part"] == part and r["listed"] == "1"
            }
            for a in arms
        }
        for a, mine in held.items():
            row = dict(
                part=part,
                arm=a,
                photographs=len(mine),
                right=sum(int(r["hit"]) for r in mine.values()),
            )
            views = {v: [r for r in mine.values() if r["view"] == v] for v in SIDES}
            found = {v: groups(some) for v, some in views.items()}
            for v, some in views.items():
                row |= {
                    f"{v}_species": mean_of(found[v]),
                    f"{v}_family": mean_of(groups(some, "family")),
                }
                row |= {
                    f"{v}_right": sum(int(r["hit"]) for r in some),
                    f"{v}_photographs": len(some),
                }
                row[f"{v}_counted"] = sum(len(x) >= FEW for x in found[v].values())
            for k in ("species", "family"):
                row[f"mean_{k}"] = float(np.nanmean([row[f"{v}_{k}"] for v in SIDES]))
            row["low"], row["high"] = interval(found.values(), rng)
            row["first_or_second"] = sum(
                r["truth"] in (r["guess"], r["second"]) for r in mine.values()
            )
            row["turned_away"] = sum(r["named"] == "0" for r in mine.values())
            for base in bases:
                if a != last or base not in held:
                    continue
                change = [
                    r | dict(step=int(r["hit"]) - int(held[base][k]["hit"]))
                    for k, r in mine.items()
                ]
                won, lost = (sum(r["step"] == s for r in change) for s in (1, -1))
                low, high = interval(
                    [groups([r for r in change if r["view"] == v], "step") for v in SIDES], rng
                )
                print(
                    f"{part}: {a} against {base} won {won} lost {lost} p {sign(won, lost):.1e} gain {low:.3f} to {high:.3f}"
                )
            out.append(row)
            print(
                f"{part:12}{a:14}",
                *(
                    f"{v} {row[v + '_species']:.3f} ({row[v + '_right']}/{row[v + '_photographs']})"
                    for v in SIDES
                ),
                f"mean {row['mean_species']:.3f} [{row['low']:.3f}, {row['high']:.3f}] family {row['mean_family']:.3f}",
                f"right {row['right']}/{row['photographs']} first two {row['first_or_second']} turned away {row['turned_away']}",
            )
            for q in ("clear", "hard"):
                some = [int(r["hit"]) for r in mine.values() if r["quality"] == q]
                if some:
                    print(f"{'':26}{q} {sum(some)}/{len(some)}", end="")
            print()
    return out


def by_species(table, last):
    arms, out = list(dict.fromkeys(r["arm"] for r in table)), []
    for part in dict.fromkeys(r["part"] for r in table):
        mine = [r for r in table if r["part"] == part and r["listed"] == "1"]
        for k in sorted({r["truth"] for r in mine}):
            cells = []
            for v in SIDES:
                some = [r for r in mine if (r["truth"], r["view"]) == (k, v)]
                row = dict(
                    part=part, species=k, view=v, photographs=len({r["at"] for r in some})
                )
                row |= {a: sum(int(r["hit"]) for r in some if r["arm"] == a) for a in arms}
                row["family"] = sum(int(r["family"]) for r in some if r["arm"] == last)
                row["false_alarms"] = sum(
                    r["guess"] == k and r["hit"] == "0" and r["view"] == v and r["arm"] == last
                    for r in mine
                )
                if row["photographs"] or row["false_alarms"]:
                    out.append(row)
                cells.append(
                    " ".join([">".join(str(row[a]) for a in arms), f"of {row['photographs']}"])
                    if some
                    else "-"
                )
            wrong = Counter(
                r["guess"]
                for r in mine
                if r["arm"] == last and r["truth"] == k and r["hit"] == "0"
            )
            print(
                f"  {part:12}{k:26}",
                *(c.ljust(18) for c in cells),
                ", ".join(f"{g} {n}" for g, n in wrong.most_common(3)),
            )
    print("  order of arms", arms)
    return out


def together(table, joint):
    out = []
    for part, a in dict.fromkeys((r["part"], r["arm"]) for r in joint):
        mine = [r for r in joint if (r["part"], r["arm"]) == (part, a) and r["listed"] == "1"]
        singles = defaultdict(list)
        for r in (
            r for r in table if (r["part"], r["arm"]) == (part, a) and r["listed"] == "1"
        ):
            singles[r["skull"], r["view"]].append(int(r["hit"]))
        for views in ("all", *sorted({r["views"] for r in mine})):
            some = [r for r in mine if views in ("all", r["views"])]
            one = [
                np.mean(singles[r["skull"], v]) for r in some for v in r["views"].split(" + ")
            ]
            row = dict(
                part=part,
                arm=a,
                views=views,
                pairs=len(some),
                together=sum(int(r["hit"]) for r in some),
            )
            out.append(
                row
                | dict(
                    one_photograph=float(np.mean(one)) if one else 0.0,
                    family=sum(int(r["family"]) for r in some),
                )
            )
            print(
                "  ",
                {k: round(v, 3) if isinstance(v, float) else v for k, v in out[-1].items()},
            )
    return out


def strangers(table, joint, last):
    out = []
    for part, a in dict.fromkeys((r["part"], r["arm"]) for r in table if r["listed"] == "0"):
        mine = [r for r in table if (r["part"], r["arm"], r["listed"]) == (part, a, "0")]
        row = dict(part=part, arm=a)
        for word, flag in (("known", "1"), ("never_met", "0")):
            some = [r for r in mine if r["taught"] == flag]
            row |= {word: len(some), word + "_refused": sum(r["named"] == "0" for r in some)}
        both = [r for r in joint if (r["part"], r["arm"], r["listed"]) == (part, a, "0")]
        row |= dict(pairs=len(both), pairs_refused=sum(r["named"] == "0" for r in both))
        out.append(row)
        print("  ", row)
        if a == last:
            names = Counter((r["truth"], r["guess"]) for r in mine if r["named"] == "1")
            print(
                "   named", ", ".join(f"{t} as {g} {n}" for (t, g), n in names.most_common(25))
            )
    return out


def certainty(table):
    for part, a in dict.fromkeys((r["part"], r["arm"]) for r in table):
        mine = [r for r in table if (r["part"], r["arm"], r["listed"]) == (part, a, "1")]
        cells = []
        for low, high in ((0, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 0.98), (0.98, 1.01)):
            some = [r for r in mine if low <= certain(r) < high]
            if some:
                cells.append(
                    f"{np.mean([certain(r) for r in some]):.2f}: {sum(int(r['hit']) for r in some)}/{len(some)}"
                )
        print(f"  {part:12}{a:14}", "  ".join(cells))
