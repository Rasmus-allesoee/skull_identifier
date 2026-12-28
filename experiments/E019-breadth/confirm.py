"""Name the finds and strangers that E018 locked, once, with the shipped code, the world list and the country.

Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/confirm.py
"""

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from names import PLAIN
from place import HOME, OUT
from ship import NEW

from skullbench import sets
from skullbench.common import digest
from skullid.identify import answer, load
from skullid.place import Places
from skullid.species import SPECIES, family, world

SOURCES = {"Naturbasen": "Denmark", "Mammals of Russia": "Russian Federation"}


def countries():
    """{photo address or iNaturalist photo number: country}"""
    out = {}
    for line in open("runs/E018/gbif.jsonl"):
        r = json.loads(line)
        out[str(r["url"])] = r.get("country")
    code = {
        r["catalogNumber"]: r["countryCode"]
        for r in map(json.loads, open(HOME / "bones.jsonl"))
    }
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        out[str(r["id"])] = code.get(str(r["record"])) or (r["where"] and tuple(r["where"]))
    return out


def vectors():
    pair = []
    for run in ("colour-final", "grey-final"):
        folder = Path(f"runs/E018/{run}/final")
        names = json.loads((folder / "names.json").read_text())["later"]
        x = sum(
            np.load(folder / f"later-{w}.npy").astype(np.float32) for w in ("photo", "alone")
        )
        pair.append(dict(zip(names, x / np.linalg.norm(x, axis=1, keepdims=True), strict=True)))
    return {n: np.stack([one[n] for one in pair]) for n in pair[0]}


def kin(label, held={}):  # noqa: B006
    """The family in the words of the world list, also for animals that are not on it."""
    if label in world():
        return family(label, True)
    if not held:
        for r in csv.DictReader(open("scratch/E019/data/mdd.csv")):
            held.setdefault(r["genus"], r["family"].capitalize())
    return PLAIN.get(held.get(label.split()[0]), held.get(label.split()[0]))


def main():
    (fitted, settings), places, where, seen = load(NEW), Places(), countries(), vectors()
    rows = []
    for name in ("scarce-finds-v1", "scarce-strangers-v1"):
        for r in sets.records_of(name):
            x = seen[f"fresh/{digest(r['id'])[:16]}.jpg"]
            land = SOURCES.get(r["source"]) or where.get(r["url"]) or where.get(r["id"])
            spot = None
            if land:
                try:
                    spot = places.at(*land) if isinstance(land, tuple) else places.find(land)
                except ValueError as e:
                    print(e)
            plain = answer(fitted, settings, x)
            truth = world()[r["label"]][0] if r["label"] in world() else r["label"]
            row = dict(
                set=name[7:-3],
                photograph=r["key"],
                truth=truth,
                view=r["view"],
                known=int(r["label"] in world()),
                northern=int(r["label"] in SPECIES),
                land=spot.text if spot else "",
            )
            row |= dict(
                without_place=plain.species[0][0],
                refused=int(plain.other > plain.species[0][1]),
            )
            if spot:
                found = answer(fitted, settings, x, spot=spot)
                rank, said, share = found.sure_of
                right = dict(
                    species=said == truth,
                    genus=said == truth.split()[0],
                    family=said == kin(r["label"]),
                ).get(rank, False)
                row |= dict(
                    with_place=found.species[0][0],
                    says=rank,
                    said=said or "",
                    share=round(share, 3),
                    right=int(right),
                    among_three=int(truth in [k for k, _ in found.species[:3]]),
                )
            rows.append(row)
    with open(OUT / "confirm.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(max(rows, key=len)), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("without a country", Counter((r["set"], bool(r["land"])) for r in rows))
    for title, some in (
        ("finds", [r for r in rows if r["set"] == "finds"]),
        ("strangers", [r for r in rows if r["set"] == "strangers"]),
        (
            "strangers with a name on the list",
            [r for r in rows if r["set"] == "strangers" and r["known"]],
        ),
        (
            "strangers off the list",
            [r for r in rows if r["set"] == "strangers" and not r["known"]],
        ),
    ):
        there = [r for r in some if r["land"]]
        print(
            title,
            len(some),
            "without place right",
            sum(r["without_place"] == r["truth"] for r in some),
            "| with place",
            len(there),
            "right",
            sum(r["with_place"] == r["truth"] for r in there),
            "same ones without",
            sum(r["without_place"] == r["truth"] for r in there),
            "among three",
            sum(r["among_three"] for r in there),
        )
        for rank in ("species", "genus", "family", "unsure"):
            mine = [r for r in there if r["says"] == rank]
            print("   says", rank, len(mine), "right", sum(r["right"] for r in mine))
    spoken = [r for r in rows if r["land"] and r["says"] != "unsure"]
    print(
        "speaks",
        len(spoken),
        "right",
        sum(r["right"] for r in spoken),
        round(np.mean([r["right"] for r in spoken]), 3),
    )


if __name__ == "__main__":
    main()
