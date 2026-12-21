"""Offline checks for E006 group isolation, control inputs and scoring."""

import csv
import importlib
import itertools
from pathlib import Path
from statistics import mean

import pytest
from PIL import Image

from skullid.prototypes import fit, rank, unit


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E006-baseline").resolve()))
    return (
        importlib.import_module("score6"),
        importlib.import_module("panel6"),
        importlib.import_module("depth"),
    )


def test_prototypes():
    head = fit([("B", [100, 0]), ("B", [0, 1]), ("A", [1, 1])])
    assert head["A"] == pytest.approx(head["B"])
    assert rank({"B": [0, 1], "A": [1, 0]}, [1, 1]) == ["A", "B"]
    for bad in ([0, 0], [1, float("nan")]):
        with pytest.raises(ValueError):
            unit(bad)


def test_control(study):
    _, panel, _ = study
    im = Image.new("RGB", (120, 60), "red")
    im.paste("black", (0, 0, 10, 5))
    im.paste("black", (110, 0, 120, 5))
    assert panel.background(im).getbbox() is None


def test_training_only(study):
    score, _, _ = study
    rows = [
        dict(group=str(i), label=label, fold=i // 2, collection="source")
        for i, label in enumerate("ABAB")
    ]
    # Every test vector points toward the opposite training class.
    x = {
        str(i): dict(crop=v, background=[1, 1])
        for i, v in enumerate([[1, 0], [0, 1], [0, 1], [1, 0]])
    }
    predictions = list(score.predict(rows, x, "fold"))
    assert all(
        r["crop"] != r["label"] and r["background"] == r["majority"] == "A" for r in predictions
    )
    with pytest.raises(ValueError, match="independent"):
        list(score.predict(rows + rows, x, "fold"))
    with pytest.raises(ValueError, match="Missing"):
        list(score.predict(rows[:-1], x, "fold"))


def test_exact_depth_check(study):
    _, _, depth = study
    scores = {"A": [1, 3], "B": [1, 2], "C": [0, 1, 3]}

    def winner(draw):
        return min(zip(scores, draw, strict=True), key=lambda pair: (-pair[1], pair[0]))[0]

    for label in scores:
        exhaustive = mean(winner(v) == label for v in itertools.product(*scores.values()))
        assert depth.expected_hit(label, scores) == pytest.approx(exhaustive)


def test_frozen_predictions(study):
    score, _, _ = study
    with Path("results/E006/predictions.csv").open() as f:
        rows = list(csv.DictReader(f))
    pooled = [r for r in rows if r["protocol"] == "pooled"]
    assert len({r["group"] for r in pooled}) == len(pooled) == 36
    assert [score.metrics(pooled, m)["correct"] for m in score.METHODS] == [3, 13, 29]
    assert score.metrics(pooled, "crop")["macro"] == pytest.approx(0.78333)
    shared = {r["group"]: r["held_out"] for r in rows if r["protocol"] == "shared"}
    transfer = [r for r in rows if r["protocol"] == "transfer"]
    assert set(shared) == {r["group"] for r in transfer}
    assert all(r["held_out"] == r["collection"] for r in transfer)
    assert all(shared.get(r["group"], r["held_out"]) == r["held_out"] for r in pooled)
