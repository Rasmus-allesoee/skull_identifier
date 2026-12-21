"""Offline checks for exact cross-collection depth comparisons."""

import csv
import importlib
from itertools import product
from pathlib import Path
from statistics import mean

import pytest


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E007-depth").resolve()))
    return importlib.import_module("compare")


def test_winner_mass_and_ties(study):
    scores = {"A": [1, 2], "B": [1, 3], "C": [0, 1, 2]}
    actual = study.winners(scores)
    draws = [
        min(zip(scores, row, strict=True), key=lambda p: (-p[1], p[0]))[0]
        for row in product(*scores.values())
    ]
    assert actual == pytest.approx({k: mean(d == k for d in draws) for k in scores})


def test_comparison_rejects_leakage_and_shortages(study):
    train = [dict(key=str(i), label=k, collection="a") for i, k in enumerate("AB")]
    test = [dict(key=str(i + 2), label=k, collection="b") for i, k in enumerate("AB")]
    with pytest.raises(ValueError, match="Unmatched"):
        list(study.compare(train, test, {}, 2))
    with pytest.raises(ValueError, match="Overlapping"):
        list(study.compare(train, train, {}, 1))
    test[0]["key"] = "0"
    with pytest.raises(ValueError, match="Overlapping"):
        list(study.compare(train, test, {}, 1))


def test_two_shot_uses_all_subsets(study):
    train = [dict(key=str(i), label=k, collection="a") for i, k in enumerate("AAABB")]
    test = [dict(key=str(i + 5), label=k, collection="b") for i, k in enumerate("AB")]
    features = {
        str(i): {"crop": v}
        for i, v in enumerate([[1, 0], [1, 0], [0, 1], [2, 1], [2, 1], [1, 0], [0, 1]])
    }
    ((_, _, first), (_, _, second)) = study.compare(train, test, features, 2, methods=("crop",))
    assert first["A"] == pytest.approx(1 / 3)
    assert second["B"] == pytest.approx(1 / 3)


def read(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def test_original_transfer_and_common_targets():
    prior = {
        r["group"]: r
        for r in read("results/E006/predictions.csv")
        if r["protocol"] == "transfer"
    }
    rows = read("results/E007/specimens.csv")
    for r in rows:
        if r["panel"] == "original":
            assert prior[r["group"]][r["method"]] == r["modal_prediction"]
    groups = {r["group"] for r in rows if r["panel"] == "ten"}
    assert len(groups) == 64
    for panel, depths, expected in [
        ("ten", ("1", "2", "all"), groups),
        ("original", ("all",), set(prior)),
        ("expanded", ("all",), set(prior)),
    ]:
        for depth, method in product(depths, ("majority", "crop", "background")):
            subset = [
                r["group"]
                for r in rows
                if (r["panel"], r["depth"], r["method"]) == (panel, depth, method)
            ]
            assert set(subset) == expected and len(subset) == len(expected)
