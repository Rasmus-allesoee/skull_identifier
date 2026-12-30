"""A typical skull length for every name, and how sure it is.

The 33 northern names keep the lengths of E014 to E018. Others come from the table of Engelman (2022), 404 species from the literature, and from the type specimens that
ruler.py measured. The rest follow from body mass by a line for each family, or order, drawn through those two. Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/sizes.py to write results/E019/lengths.csv.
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
OWN = 0.08  # how much grown skulls of one species vary, the middle of the measured ones
SCALE = 0.03  # how far the scale on a photograph may mislead
# Rounded from general knowledge like TYPICAL in skullid.species, for farm animals and great whales, whose mass says little about the skull.
JUDGED = {
    "Capra hircus": (230, 0.15), "Equus asinus": (420, 0.12), "Balaena mysticetus": (5500, 0.2), "Balaenoptera acutorostrata": (1800, 0.2), "Balaenoptera borealis": (3700, 0.2),
    "Balaenoptera edeni": (3200, 0.2), "Balaenoptera musculus": (5500, 0.2), "Balaenoptera physalus": (4800, 0.2), "Berardius bairdii": (1400, 0.2), "Eubalaena australis": (4300, 0.2),
    "Eubalaena glacialis": (4300, 0.2), "Hyperoodon ampullatus": (1400, 0.2), "Hyperoodon planifrons": (1300, 0.2), "Megaptera novaeangliae": (3800, 0.2), "Physeter macrocephalus": (4500, 0.25),
}  # fmt: skip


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


def typed():
    """Lengths measured on the photographs of type specimens, see ruler.py. {name: (log mm, skulls)}"""
    path = Path("results/E019/type-lengths.csv")
    if not path.exists():
        return {}
    return {r["species"]: (math.log(float(r["typical_mm"])), int(r["skulls"])) for r in csv.DictReader(path.open())}


def kin():
    """Family and order of a name, from the database, and from GBIF for farm animals that it does not list."""
    from today import species, valid

    gbif = json.loads(PLACE.read_text())

    def of(k):
        row = valid().get(species(k))
        if row:
            return row["family"].capitalize(), row["order"].capitalize()
        r = gbif.get(k) or {}
        return r.get("family"), r.get("order")

    return of


def lines(anchors, kin_of):
    """Length from mass with one slope for all. A family with five known skulls gets a line of its own, others share that of their order.

    Returns {family or order: (start, spread when a species is left out, species)}. Bats need this, since the literature holds hardly any and an order's
    line drawn by rodents makes them a quarter too long.
    """
    groups = defaultdict(list)
    for k, (gram, mm) in anchors.items():
        for g in set(kin_of(k)) - {None}:
            groups[g].append((gram, mm))
    orders = [np.array(g) for k, g in groups.items() if not k.endswith("idae") and len(g) >= 3]
    x, y = (np.concatenate([g[:, i] - g[:, i].mean() for g in orders]) for i in (0, 1))
    slope = float(x @ y / (x @ x))
    out = {}
    for k, g in groups.items():
        starts = np.array([mm - slope * gram for gram, mm in g])
        n = len(starts)
        off = (starts - starts.mean()) * n / max(n - 1, 1)
        if n >= 5 or not k.endswith("idae") and n >= 3:
            out[k] = float(np.median(starts)), float(np.sqrt((off**2).mean())), n
    return slope, out


def table(names, measured=None):
    """{name: (log mm, spread, source)}. The spread holds what one species varies and how unsure the typical length is."""
    from today import species

    held = json.loads(
        str(np.load("runs/models/north-33-pair.npz", allow_pickle=True)["settings"])
    )["lengths"]
    gbif, kin_of = json.loads(PLACE.read_text()), kin()
    measured = typed() if measured is None else measured
    today = lambda some: {species(k) or k: v for k, v in reversed(some.items())} | some  # noqa: E731
    known, mass = today(literature()), today(masses())
    also = lambda k: [k, species(k), (gbif.get(k) or {}).get("species") or k]  # noqa: E731
    first = lambda some, k: next((some[x] for x in also(k) if x in some), None)  # noqa: E731
    anchors = {k: (math.log(gram), math.log(mm)) for k, (mm, gram, _) in known.items() if k == species(k)}
    for k, (mm, _) in measured.items():
        gram, read = first(mass, k), first(known, k)
        if gram:
            anchors[species(k) or k] = math.log(gram), (mm + math.log(read[0])) / 2 if read else mm
    slope, starts = lines(anchors, kin_of)
    everyone = float(np.median([v[0] for k, v in starts.items() if not k.endswith("idae")]))
    genus = defaultdict(list)
    for k, v in mass.items():
        genus[k.split()[0]].append(math.log(v))
    out = {}
    for k in names:
        read, mine, gram, kindred = first(known, k), measured.get(k), first(mass, k), genus[k.split()[0]]
        gram, unsure = (math.log(gram), 0.0) if gram else (np.mean(kindred), 0.15) if kindred else (None, 0.0)  # a genus holds small and large species
        start, off, _ = next((starts[g] for g in kin_of(k) if g in starts), (everyone, 0.2, 0))
        if k in held["centres"]:
            out[k] = (
                held["centres"][k],
                math.hypot(held["own"].get(k, held["spread"]), held["regional"]),
                "E018",
            )
        elif k in JUDGED:
            out[k] = math.log(JUDGED[k][0]), JUDGED[k][1], "judged"
        elif read or mine:
            told = []  # (log mm, how unsure)
            if read:
                told.append((math.log(read[0]), READ))
            if mine:
                told.append((mine[0], math.hypot(OWN / math.sqrt(mine[1]), SCALE)))
            weight = np.array([1 / s**2 for _, s in told])
            middle = float(weight @ [v for v, _ in told] / weight.sum())
            out[k] = middle, math.hypot(OWN, 1 / math.sqrt(weight.sum())), "literature" if not mine else "measured" if not read else "both"
        elif gram is not None:
            out[k] = start + slope * gram, math.hypot(OWN, off, unsure), "body mass"
    for k in names:  # nobody weighed it, so the middle of its genus or else of its family has to do
        if k not in out:
            family = kin_of(k)[0]
            near = [out[n][0] for n in out if n.split()[0] == k.split()[0]] or [out[n][0] for n in out if kin_of(n)[0] == family]
            if near:
                out[k] = float(np.median(near)), 0.3, "relatives"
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
