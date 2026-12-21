"""Fresh targets must face the full training vocabulary at every depth."""

import csv
import importlib
from collections import Counter
from pathlib import Path
from statistics import mean

import pytest


def read(name):
    with Path(name).open() as f:
        return list(csv.DictReader(f))


def test_absent_target_species_can_win(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E007-depth").resolve()))
    compare = importlib.import_module("compare").compare
    train = [dict(key=k, label=k, collection="train") for k in "AB"]
    test = [dict(key="q", label="A", collection="test")]
    features = {k: {"crop": [1, 0] if k == "A" else [0, 1]} for k in "ABq"}
    args = (train, test, features, 1, ("crop",))
    with pytest.raises(ValueError, match="Unmatched"):
        list(compare(*args))
    [(_, _, scores)] = compare(*args, candidates=["A", "B"])
    assert scores == {"A": 0, "B": 1}
    with pytest.raises(ValueError, match="Invalid"):
        list(compare(*args, candidates=["B"]))


def test_frozen_queries_and_error_mass():
    reviews = read("experiments/E009-replication/review.csv")
    kept = {r["key"] for r in reviews if r["status"] == "keep"}
    assert len(kept) == 42 and len(reviews) == 57
    paired = read("results/E009/paired.csv")
    assert Counter((r["group"], r["depth"]) for r in paired) == Counter(
        (key, depth) for key in kept for depth in ("1", "2", "all")
    )
    errors = Counter()
    for r in read("results/E009/errors.csv"):
        assert r["predicted"] != r["truth"]
        errors[r["group"], r["depth"], r["method"]] += float(r["frequency"])
    for r in paired:
        for m in ("crop", "fusion"):
            assert float(r[m]) + errors[r["group"], r["depth"], m] == pytest.approx(1)
            if r["depth"] == "all":
                assert float(r[m]) == int(r["truth"] == r[m + "_mode"])


def test_species_and_direction_weights():
    paired = read("results/E009/paired.csv")
    for result in read("results/E009/summary.csv"):
        rows = [
            r
            for r in paired
            if r["depth"] == result["depth"]
            and r["target"] == result["target"]
            and (result["scope"] == "all" or r["truth"] != "Pipistrellus pipistrellus")
        ]
        labels = {r["truth"] for r in rows}
        assert len(rows) == int(result["targets"])
        assert len(labels) == int(result["species"])
        assert result["candidates"] == "10"
        for m in ("crop", "fusion"):
            macro = mean(mean(float(r[m]) for r in rows if r["truth"] == k) for k in labels)
            assert macro == pytest.approx(float(result[m]), abs=1e-7)
