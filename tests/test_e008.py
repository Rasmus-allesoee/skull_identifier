"""Small offline checks for the paired mask treatment and denominator."""

import csv
import importlib
from pathlib import Path

import pytest
from PIL import Image


@pytest.fixture
def study8(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E008-background").resolve()))
    return importlib.import_module("study")


def test_same_scale_and_threshold(study8):
    im = Image.new("RGB", (9, 4), (150, 100, 20))
    before = im.tobytes()
    alpha = Image.new("L", im.size, 127)
    alpha.putpixel((4, 2), 128)
    views = study8.variants(im, alpha)
    assert all(v.size == im.size for v in views.values())
    assert views["segmented"].getbbox() == (4, 2, 5, 3)
    assert views["segmented"].getpixel((4, 2)) == im.getpixel((4, 2))
    assert views["grey"].getpixel((0, 0)) == (128, 128, 128)
    assert views["silhouette"].getpixel((4, 2)) == (255, 255, 255)
    assert im.tobytes() == before
    with pytest.raises(ValueError):
        study8.variants(im, Image.new("L", (4, 9)))


def test_empty_mask_is_retained(study8):
    im = Image.new("RGB", (10, 10), "white")
    views = study8.variants(im, Image.new("L", im.size))
    assert views["segmented"].getbbox() is None
    assert views["silhouette"].getbbox() is None
    assert len(views) == 3


def test_identical_panel():
    with Path("results/E007/specimens.csv").open() as f:
        baseline = {
            (r["group"], r["depth"]): r
            for r in csv.DictReader(f)
            if r["panel"] == "ten" and r["method"] == "crop"
        }
    with Path("results/E008/paired.csv").open() as f:
        paired = list(csv.DictReader(f))
    assert len(paired) == len(baseline) == 64 * 3
    assert {(r["group"], r["depth"]) for r in paired} == set(baseline)
    for r in paired:
        b = baseline[r["group"], r["depth"]]
        assert (r["truth"], r["target"], r["crop"], r["crop_mode"]) == (
            b["truth"],
            b["target"],
            b["expected_hit"],
            b["modal_prediction"],
        )
        assert all(0 <= float(r[m]) <= 1 for m in ("segmented", "grey", "silhouette"))


def test_fusion_groups_and_corners():
    with Path("results/E008/masks.csv").open() as f:
        masks = list(csv.DictReader(f))
    assert len(masks) == 64
    assert all(float(r["corner_retained"]) == 0 for r in masks)
    with Path("results/E008/fusion_pairs.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 192
    assert {(r["depth"], r["group"]) for r in rows} == {
        (d, m["group"]) for m in masks for d in ("1", "2", "all")
    }
