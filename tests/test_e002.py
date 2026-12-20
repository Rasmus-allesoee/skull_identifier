"""Offline geometry, specimen grouping and review consistency for E002."""

import importlib
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

HERE = Path("experiments/E002-crops")


@pytest.fixture
def modules(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return (importlib.import_module("review"), importlib.import_module("score"))


def test_geometry(modules):
    review, _ = modules
    assert review.metrics(None, (1, 1, 2, 2)) == (0, 0)
    assert review.metrics((1, 1, 2, 2), (0, 0, 0, 0)) == (0, 0)
    assert review.metrics((0, 0, 20, 20), (0, 0, 10, 10)) == (1, 0.25)
    assert review.metrics((0, 0, 5, 10), (0, 0, 10, 10)) == (0.5, 0.5)


def test_reject_card(modules):
    review, _ = modules
    im = Image.new("RGB", (200, 140))
    draw = ImageDraw.Draw(im)
    draw.rectangle((10, 80, 170, 125), fill="white")
    assert review.crop(im, True) is None
    draw.ellipse((50, 20, 125, 55), fill=(191, 150, 90))
    x, y, u, v = review.crop(im, True)
    assert x <= 50 and y <= 20 and u > 125 and 55 < v < 80


def test_review_integrity(modules):
    review, score = modules
    ratings = score.table(HERE / "ratings.csv")
    boxes = review.read_boxes()
    assert boxes.keys() == ratings.keys()
    for key, box in boxes.items():
        assert any(box) == (ratings[key]["condition"] != "absent")
    import csv

    with Path("results/E002/views.csv").open() as f:
        views = list(csv.DictReader(f))
    with Path("results/E002/summary.csv").open() as f:
        summaries = list(csv.DictReader(f))
    for method in ["base", "warm"]:
        metrics = {
            r["id"]: {
                k: r[k]
                for k in (
                    "id",
                    "group",
                    "collection",
                    "ref_width",
                    "predicted",
                    "recall",
                    "iou",
                )
            }
            for r in views
            if r["method"] == method
        }
        rows = score.score(metrics, ratings, method)
        assert not any(r["usable"] and r["text"] != "none" for r in rows)
        summary = next(r for r in summaries if r["method"] == method and r["subset"] == "all")
        assert all(float(summary[k]) == v for k, v in score.summarize(rows).items())
