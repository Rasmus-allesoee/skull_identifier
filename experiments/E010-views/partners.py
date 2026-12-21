"""Rejoin reviewed palatal groups to a single lateral image in the pinned snapshot."""

import json
import sys
from collections import Counter
from itertools import groupby
from pathlib import Path

from skullaudit.naturalis import archive_rows, pair_candidates

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E010")
RESULTS = Path("results/E010")
PREV = HERE.parent / "E009-replication"
sys.path.insert(0, str(PREV))
from freeze9 import lock, prepare  # noqa: E402
from pilot import acquire, digest, source  # noqa: E402


def partners():
    train, _, _, queries, _, sha = prepare()
    if sha != (PREV / "groups.sha256").read_text().strip():
        raise ValueError("Palatal groups changed")
    path = Path("data/raw/naturalis.zip")
    if (
        digest(path.read_bytes())
        != "e57a206ee57deb77d3cc2c1ddc71c3674f345407cb6e4b182963038004f601c5"
    ):
        raise ValueError("Archive changed")
    records = list(archive_rows(path, Counter()))
    pairs = {c: (label, lat, pal) for c, label, lat, pal in pair_candidates(records)}
    output = []
    for r in train + queries:
        c = r["catalog"]
        label, lat, pal = pairs[c]
        (rec,) = [
            v
            for v in records
            if v["catalogNumber"] == c and v["occurrenceID"] == r["record"]["occurrenceID"]
        ]
        (media,) = [m for m in rec["media"] if m["identifier"] == lat]
        if not (
            label == r["label"]
            and r["media"]["identifier"] == pal
            and r["media"] in rec["media"]
            and rec["license"] == "CC0 1.0"
            and rec["scientificName"].split()[:2] == label.split()
            and rec["basisOfRecord"] == "PreservedSpecimen"
            and rec["individualCount"] == "1"
            and not rec.get("identificationQualifier")
            and media["type"] == "StillImage"
            and media["description"].casefold() == (c + "_lat").casefold()
            and lat.startswith("https://medialib.naturalis.nl/file/id/")
            and media["license"] == "https://creativecommons.org/publicdomain/zero/1.0/"
        ):
            raise ValueError(r["key"])
        output.append(
            dict(
                key=r["key"],
                catalog=c,
                collection=r["collection"],
                label=label,
                media=media,
                pal_sha=r["sha"],
            )
        )
    if len(output) != 106 or len({source(r) for r in output}) != 106:
        raise ValueError("Partner count")
    return output


def cell(r):
    return r["label"], r["collection"]


def selected(panel):
    # Only existing partners in the seven focal labels with bilateral potential.
    focal = {"Callosciurus", "Martes", "Myotis", "Plecotus", "Sciurus", "Sundasciurus"}
    skip = {("Martes foina", "RMNH"), ("Sciurus vulgaris", "ZMA")}
    available = [
        r
        for r in panel
        if r["key"][0] in "79" and r["label"].split()[0] in focal and cell(r) not in skip
    ]
    order = sorted(
        available, key=lambda r: (cell(r), digest(("E010:" + r["catalog"]).encode()))
    )
    return [r for _, g in groupby(order, cell) for r in list(g)[:4]]


if __name__ == "__main__":
    panel = partners()
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "pool.json").write_text(json.dumps(panel))
    cached = [r for r in panel if r["key"][0] in "235"]
    extra = selected(panel)
    if sys.argv[1:] == ["--plan"]:
        print(len(cached), len(extra), lock(panel), lock(extra), Counter(map(cell, extra)))
    elif sys.argv[1:] in ([], ["--fetch"]):
        if [lock(panel), lock(extra)] != (HERE / "selection.sha256").read_text().split() or len(
            extra
        ) != 45:
            raise ValueError("Selection drift")
        for group, items in [("cached", cached), ("add", extra)]:
            folder = OUT / group
            folder.mkdir(exist_ok=True)
            acquire(items, group == "add" and sys.argv[1:] == ["--fetch"], folder)
    else:
        raise ValueError("Unknown arguments")
