"""Check consistency of the immutable E001 tables without network requests."""

import csv
import json
from pathlib import Path

ROOT = Path("results/E001")


def test_pair_depth():
    result = json.loads((ROOT / "naturalis.json").read_text())
    with (ROOT / "naturalis-species.csv").open() as f:
        rows = list(csv.DictReader(f))
    sizes = [int(r["paired_catalog_numbers"]) for r in rows]
    assert len(set(r["species"] for r in rows)) == result["labels"] == len(rows)
    assert sum(sizes) == result["pairs"]
    for cutoff, count in result["depth"].items():
        assert sum(n >= int(cutoff) for n in sizes) == count
