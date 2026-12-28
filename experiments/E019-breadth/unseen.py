"""Open world-finds-v1 once. 437 finds of 143 species by people whom no model ever saw, named by the tool as it was and with the naming step that learned the left-out finds.

Every find is named without a place, with only its country, and at its exact place with a table that knows nothing its finder recorded, see pack.py apart.
Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/unseen.py OLD.npz NEW.npz
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from confirm import kin
from pack import APART
from place import HOME, OUT

from skullbench import sets
from skullid.identify import answer, load
from skullid.place import Places
from skullid.species import SPECIES, world


def countries(records):
    """The country GBIF gives for a record, or for the nearest bone record when it does not list this one."""
    bones = [json.loads(line) for line in open(HOME / "bones.jsonl")]
    bones = [r for r in bones if r["countryCode"] and r["decimalLatitude"] is not None]
    known = {r["catalogNumber"]: r["countryCode"] for r in bones}
    at = np.radians([[r["decimalLatitude"], r["decimalLongitude"]] for r in bones])
    out = {}
    for r in records:
        if str(r["record"]) in known:
            out[r["key"]] = known[str(r["record"])]
            continue
        if not r["place"]:  # its finder keeps the place hidden
            continue
        a, o = np.radians(r["place"])
        near = np.sin(a) * np.sin(at[:, 0]) + np.cos(a) * np.cos(at[:, 0]) * np.cos(
            at[:, 1] - o
        )
        out[r["key"]] = bones[int(near.argmax())]["countryCode"]
    return out


def vectors(records, folder="runs/E019/more-finds/all"):
    names, pair = json.loads((Path(folder) / "names.json").read_text()), []
    here = [names.index(r["name"]) for r in records]
    for run in ("colour-final", "grey-final"):
        x = sum(
            np.load(f"{folder}/{run}-{w}.npy")[here].astype(np.float32)
            for w in ("photo", "alone")
        )
        pair.append(x / np.linalg.norm(x, axis=1, keepdims=True))
    return np.stack(pair, 1)


def named(model, records, x, lands, places):
    (fitted, settings), rows = load(model), []
    for r, v in zip(records, x, strict=True):
        truth = world()[r["label"]][0] if r["label"] in world() else r["label"]
        land = lands.get(r["key"])
        spots = dict(
            country=places.find(land) if land else None,
            exact=places.at(*r["place"]) if r["place"] else None,
        )
        row = dict(
            photograph=r["key"],
            truth=truth,
            view=r["view"],
            northern=int(r["label"] in SPECIES),
            land=land or "",
        )
        found = answer(fitted, settings, v)
        row["none"] = found.species[0][0]
        for how, spot in spots.items():
            if spot is None:
                continue
            found = answer(fitted, settings, v, spot=spot)
            rank, said, share = found.sure_of
            right = dict(
                species=said == truth,
                genus=said == truth.split()[0],
                family=said == kin(r["label"]),
            ).get(rank, False)
            row |= {
                how: found.species[0][0],
                f"{how}_three": int(truth in [k for k, _ in found.species[:3]]),
                f"{how}_says": rank,
                f"{how}_said": said or "",
                f"{how}_right": int(right),
                f"{how}_share": round(share, 3),
            }
        rows.append(row)
    return rows


def main(*models):
    records = sets.records_of("world-finds-v1")
    x, lands, places = vectors(records), countries(records), Places(APART)
    out = []
    for model in models:
        rows = named(model, records, x, lands, places)
        out += [dict(model=Path(model).stem, **r) for r in rows]
        print(
            "\n" + Path(model).stem,
            len(rows),
            "finds, right without a place",
            sum(r["none"] == r["truth"] for r in rows),
        )
        for how in ("country", "exact"):
            some = [r for r in rows if how in r]
            spoken = [r for r in some if r[f"{how}_says"] != "unsure"]
            print(
                f"{how}: first {sum(r[how] == r['truth'] for r in some)} of {len(some)}, among three {sum(r[f'{how}_three'] for r in some)},",
                f"speaks {len(spoken)}, right {sum(r[f'{how}_right'] for r in spoken)} = {np.mean([r[f'{how}_right'] for r in spoken]):.3f}",
                {k: (n, sum(r[f"{how}_right"] for r in some if r[f"{how}_says"] == k)) for k, n in Counter(r[f"{how}_says"] for r in some).items()},
            )  # fmt: skip
    with open(OUT / "unseen.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(max(out, key=len)), lineterminator="\n")
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main(*sys.argv[1:])
