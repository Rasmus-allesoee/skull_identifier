"""A typical skull length for every name, and how sure it is.

The 33 northern names keep the lengths of E014 to E018. Others come from the table of Engelman (2022), 404 species from the literature, and the rest from body mass
by a line per order of mammals fitted on that table. Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/sizes.py to write results/E019/lengths.csv.
"""

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
from mistakes import MASS

TABLE, PLACE = Path("runs/E019/engelman.csv"), Path("runs/E019/place/names.json")
READ = 0.05  # how far a length from the literature may lie from the mean of finds
# Rounded from general knowledge like TYPICAL in skullid.species, for farm animals whose mass says little about the skull.
JUDGED = {"Capra hircus": (230, 0.15), "Equus asinus": (420, 0.12)}


def literature():
    out = {}
    for r in csv.DictReader(TABLE.open(encoding="latin1")):
        try:
            out[r["species"].replace("_", " ")] = (
                float(r["skull_length"]),
                float(r["bm"]),
                r["group"],
            )
        except ValueError:
            continue
    return out


def masses():
    out = {}
    for r in csv.DictReader(open("runs/E019/pantheria.txt", encoding="latin1"), delimiter="\t"):
        if float(r["5-1_AdultBodyMass_g"]) > 0:
            out[r["MSW05_Binomial"]] = float(r["5-1_AdultBodyMass_g"])
    return out | MASS


def lines(known, order_of):
    """Length from mass, one line per order with a shared slope, and the spread around it when a species is left out."""
    groups = defaultdict(list)
    for k, (mm, gram, _) in known.items():
        if order_of(k):
            groups[order_of(k)].append((math.log(gram), math.log(mm)))
    x = np.concatenate(
        [[a - np.mean([p[0] for p in g]) for a, _ in g] for g in groups.values()]
    )
    y = np.concatenate(
        [[b - np.mean([p[1] for p in g]) for _, b in g] for g in groups.values()]
    )
    slope = float(x @ y / (x @ x))
    out = {}
    for k, g in groups.items():
        starts = np.array([b - slope * a for a, b in g])
        n = len(starts)
        off = (starts - starts.mean()) * n / max(n - 1, 1)
        out[k] = float(starts.mean()), float(np.sqrt((off**2).mean())) if n >= 4 else None, n
    return slope, out


def table(names):
    """{name: (log mm, spread, source)}. The spread holds what one species varies and how unsure the typical length is."""
    held = json.loads(
        str(np.load("runs/models/north-33-pair.npz", allow_pickle=True)["settings"])
    )["lengths"]
    gbif, known, mass = json.loads(PLACE.read_text()), literature(), masses()
    also = lambda k: [k, (gbif.get(k) or {}).get("species") or k]  # noqa: E731
    order_of = lambda k: (gbif.get(k) or {}).get("order") or orders.get(k.split()[0])  # noqa: E731
    orders = {k.split()[0]: v["order"] for k, v in gbif.items() if v["order"]}
    for r in csv.DictReader(open("scratch/E019/data/mdd.csv")):
        orders.setdefault(r["genus"], r["order"].capitalize())
    slope, starts = lines(known, order_of)
    everyone = np.mean([v[0] for v in starts.values()])
    own = 0.08  # how much grown skulls of one species vary, the middle of the measured ones
    genus = defaultdict(list)
    for k, v in mass.items():
        genus[k.split()[0]].append(math.log(v))
    out = {}
    for k in names:
        read = next((known[x] for x in also(k) if x in known), None)
        gram = next((math.log(mass[x]) for x in also(k) if x in mass), None)
        gram = (
            gram
            if gram is not None
            else np.mean(genus[k.split()[0]])
            if genus[k.split()[0]]
            else None
        )
        start, off, _ = starts.get(order_of(k), (everyone, None, 0))
        if k in held["centres"]:
            out[k] = (
                held["centres"][k],
                math.hypot(held["own"].get(k, held["spread"]), held["regional"]),
                "E018",
            )
        elif k in JUDGED:
            out[k] = math.log(JUDGED[k][0]), JUDGED[k][1], "judged"
        elif read:
            out[k] = math.log(read[0]), math.hypot(own, READ), "literature"
        elif gram is not None:
            out[k] = start + slope * gram, math.hypot(own, off or 0.2), "body mass"
    family = {r["name"]: r["family"] for r in csv.DictReader(open("src/skullid/world.csv"))}
    for (
        k
    ) in names:  # nobody weighed it, so the middle of its genus or else of its family has to do
        if k not in out:
            kin = [out[n][0] for n in out if n.split()[0] == k.split()[0]] or [
                out[n][0] for n in out if family.get(n) == family.get(k)
            ]
            if kin:
                out[k] = float(np.mean(kin)), 0.3, "relatives"
    return out, slope, starts


if __name__ == "__main__":
    names = [r["name"] for r in csv.DictReader(open("src/skullid/world.csv"))]
    found, slope, starts = table(names)
    print(
        "slope",
        round(slope, 3),
        {
            k: (round(math.exp(v[0]), 1), v[1] and round(v[1], 2), v[2])
            for k, v in starts.items()
        },
    )
    with open("results/E019/lengths.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["species", "typical_mm", "spread", "source"])
        w.writerows(
            [k, round(math.exp(a), 1), round(s, 3), how] for k, (a, s, how) in found.items()
        )
    from collections import Counter

    print(
        len(names),
        "names",
        Counter(v[2] for v in found.values()),
        "without",
        [k for k in names if k not in found],
    )
