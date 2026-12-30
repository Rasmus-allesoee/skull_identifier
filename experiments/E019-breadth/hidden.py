"""Can photographs of 3D scans, or of museum skulls off their ground, teach a species whose photographs the naming step never saw?

hidden.py jobs         writes the quarters of hidden species to results/E019/hidden-quarters.csv and the jobs for kaggle/refit.py into kaggle/jobs.json
hidden.py wanted       lists the names whose pictures the tests need, hidden ones and those with fewer than FEW finds, for kaggle/see.py
hidden.py score        names the development finds with every arm and applies the rule, results/E019/hidden.csv and hidden-species.csv
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

OUT = Path("results/E019")
JOBS = Path("experiments/E019-breadth/kaggle/jobs.json")
QUARTERS, LEAST, FEW = 4, 3, 20
SCANS, TYPES = dict(kinds=["scans"]), dict(kinds=["types"])
# What teaches the hidden names. "what" says which of their photographs are taken away.
WAYS = {
    "nothing": dict(what="all"),
    "scans": dict(what="all", scans=SCANS),
    "scans-as-finds": dict(what="all", scans=dict(SCANS, world="finds")),
    "types": dict(what="all", scans=TYPES),
    "scans-types": dict(what="all", scans={}),
    "museum": dict(what="finds"),
    "museum-scans": dict(what="finds", scans=SCANS),
}

KEPT = ("scans", "types", "scans-types")  # ways that are also told with a second layer for the new names alone, see Joined in thin.py


def read(path):
    return list(csv.DictReader(open(path)))


def twins():
    """What the tool calls the species that the scans write otherwise."""
    return {r["given"]: r["label"] for r in read(OUT / "scan-names.csv") if r["given"] != r["label"]}


def scanned():
    """Species with a good scan, by the name the tool gives them, and how many skulls."""
    good = Counter(r["species"] for r in read(OUT / "scans.csv"))
    good += Counter(r["species"] for r in read(OUT / "models3d-look.csv") if r["verdict"] == "good")
    good += Counter(r["given"] for r in read(OUT / "figshare3d.csv"))
    out, other = Counter(), twins()
    for k, n in good.items():
        out[other.get(k, k)] += n
    return out


def typed():
    """Species with a good picture of a type specimen without its ground, and how many skulls."""
    return Counter(k for k, _ in {(r["label"], r["record"]) for r in read("runs/E019/upload/types/skulls.csv")})


def taught(way, r):
    """Whether this way had any picture to teach the species with. One that had none says nothing about it."""
    kinds = WAYS[way].get("scans", {}).get("kinds", ["scans", "types"]) if way in WAYS else ["scans", "types"]
    return any(int(r[k]) for k in kinds)


def jobs():
    from mistakes import Bench

    b, scans, types = Bench(), scanned(), typed()
    finds = Counter(b.truth[b.finds])
    some = [k for k, n in finds.items() if n >= LEAST and (scans[k] or types[k])]
    some.sort(key=lambda k: (b.family(k), k))  # relatives go to different quarters
    quarter = {k: i % QUARTERS for i, k in enumerate(some)}
    with open(OUT / "hidden-quarters.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["species", "family", "quarter", "scans", "types", "finds"])
        w.writerows([k, b.family(k), quarter[k], scans[k], types[k], finds[k]] for k in some)
    print(len(some), "species,", sum(finds[k] for k in some), "finds,", Counter(quarter.values()))
    for name, n in (("scans", scans), ("types", types)):
        print(name, sum(bool(n[k]) for k in some), "species,", sum(finds[k] for k in some if n[k]), "finds")
    all_jobs = json.loads(JOBS.read_text())
    base = all_jobs["layer-grey"]
    for run in ("grey", "free-a"):
        for q in range(QUARTERS):
            hide = sorted(k for k in some if quarter[k] == q)
            arms = {}
            for way, arm in WAYS.items():
                arm = dict(arm, hide=hide, trust=0.5)
                if "scans" in arm:
                    arm["scans"] = dict(arm["scans"], only=hide)
                arms[f"h{q}-{way}"] = arm
            all_jobs[f"hidden-{run}-{q}"] = dict(
                base,
                hours=8,
                after=[
                    *base["after"],
                    "lay-smith",
                    "lay-again",
                    "lay-sketch",
                    "lay-fig",
                    "lay-types",
                    "see-scans",
                ],
                settings=dict(
                    rows=["more.csv", "laid.csv"],
                    more=["more-finds"],
                    scans="see-scans",
                    twins=twins(),
                    runs=[run],
                    arms=arms,
                ),
            )
    JOBS.write_text(json.dumps(all_jobs, indent=1) + "\n")


def wanted(most=24, tested=48):
    """The graphics card has too little time left to describe everything before the year ends, and names with many finds gain nothing from scans."""
    finds = Counter(json.loads(Path("runs/E019/layer-grey/half-grey-finds.json").read_text()))
    hidden = {r["species"] for r in read(OUT / "hidden-quarters.csv")}
    names = read(OUT / "scan-names.csv")  # some lists write the name of today already, so both spellings are asked for
    given = {r[k]: r["label"] for r in names for k in ("given", "label")} | {k: k for k in typed()}
    rows = [dict(label=g, most=tested if k in hidden else most) for g, k in sorted(given.items()) if k in hidden or finds[k] < FEW]
    with open("runs/E019/upload/types/wanted.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "of", len(given), "names,", sum(finds[given[r["label"]]] == 0 for r in rows), "without a find")


def score(folder="runs/E019/hidden"):
    """The rule: a third of the hidden finds that the pair names today come back, and the other finds lose at most half a point. Each way is judged on the species
    it had pictures of.

    Every name in the world competes, as in the tool when it knows the place. Without the place is told beside.
    A second layer for the new names was thought of after the first scores were known.
    """
    from mistakes import Bench
    from place import HOME
    from thin import arm_of

    quarters = {r["species"]: r for r in read(OUT / "hidden-quarters.csv")}
    b = Bench()
    with np.load(HOME / "seen-every.npz") as z:
        seen = {k: z[k] for k in z}
    rows = seen["rows"]
    truth, finds = b.truth[rows], b.finds[rows]

    def named(where, arm):
        """For every find whether the right name comes first, and whether it is among three, without and with the place."""
        a = arm_of(where, arm, seen, rows)
        k, s = a.pair(np.ones(len(a.names), bool))
        out = []
        for v in (s, s + a.place(np.ones(len(k), bool))):
            own = np.where(k[None] == truth[:, None], v, -np.inf).max(1)
            rank = np.where(np.isfinite(own), (v > own[:, None]).sum(1), len(k))
            out += [rank == 0, rank < 3]
        return out

    half, total, each = named("runs/E019/thin", "half@20"), {}, []
    for q in range(QUARTERS):
        mine = np.isin(truth, [k for k, r in quarters.items() if int(r["quarter"]) == q])
        got = {way: named(folder, f"h{q}-{way}@20") for way in WAYS}
        for way in KEPT:
            got[f"{way}, old names kept"] = named(folder, f"h{q}-nothing@20>h{q}-{way}@20")
        for name, g in dict(got, today=half).items():
            way, t = name.partition(",")[0], total.setdefault(name, Counter())
            own = finds & mine & np.isin(truth, [k for k, r in quarters.items() if taught(way, r)])
            for n, how in ((0, "photo"), (2, "place")):
                t[f"hidden_today_{how}"] += int(half[n][own].sum())
                t[f"hidden_right_{how}"] += int(g[n][own].sum())
                t[f"hidden_three_{how}"] += int(g[n + 1][own].sum())
                t[f"back_{how}"] += int((g[n] & half[n])[own].sum())
                t[f"others_{how}"] += int(g[n][finds & ~mine].sum())
            t["hidden"] += int(own.sum())
            t["others"] += int((finds & ~mine).sum())
        for k in sorted(set(truth[finds & mine])):
            at = finds & (truth == k)
            row = dict(species=k, scans=quarters[k]["scans"], types=quarters[k]["types"], finds=int(at.sum()))
            row |= {w: int(g[2][at].sum()) for w, g in dict(today=half, **got).items() if "," not in w}
            each.append(row)
    out = []
    for way, t in total.items():
        back = t["back_place"] / t["hidden_today_place"]
        lost = (total["nothing"]["others_place"] - t["others_place"]) / t["others"]
        row = dict(way=way, **t, back=round(back, 3), others_lost_points=round(100 * lost, 2))
        row["holds"] = way.startswith(("scans", "types")) and back >= 1 / 3 and lost <= 0.005
        out.append(row)
        print(*(f"{x}={v}" for x, v in row.items()), flush=True)
    for name, some in (("hidden.csv", out), ("hidden-species.csv", each)):
        with open(OUT / name, "w", newline="") as f:
            w = csv.DictWriter(f, list(some[0]), lineterminator="\n")
            w.writeheader()
            w.writerows(some)
    for kind in ("scans", "types"):
        for low, high in ((1, 1), (2, 3), (4, 99)):  # how much another skull helps
            some = [r for r in each if low <= int(r[kind]) <= high]
            print(
                f"{low} to {high} skulls of {kind}, {len(some)} species:",
                {w: sum(r[w] for r in some) for w in ("finds", "today", *WAYS)},
            )


if __name__ == "__main__":
    dict(jobs=jobs, wanted=wanted, score=score)[sys.argv[1]](*sys.argv[2:])
