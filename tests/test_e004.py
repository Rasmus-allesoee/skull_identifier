"""Small offline regression checks for the E004 paired recovery accounting."""

import csv
import importlib
from pathlib import Path

import pytest
from PIL import Image

HERE = Path("experiments/E004-masks")
RESULTS = Path("results/E004")


@pytest.fixture
def study(monkeypatch):
    monkeypatch.syspath_prepend(str(HERE.resolve()))
    return importlib.import_module("audit"), importlib.import_module("recovery")


def test_pixel_contract(study):
    audit, _ = study
    im = Image.new("RGB", (20, 20), (70, 60, 50))
    untouched = im.tobytes()
    poly = [(3, 3), (13, 8), (9, 14)]
    patch, mask = audit.render(im, poly)
    assert im.tobytes() == untouched
    assert patch.size == im.size
    assert set(mask.get_flattened_data()) == {0, 255}
    assert patch.getpixel((4, 13)) == im.getpixel((4, 13))
    assert patch.getpixel((8, 8)) == (128, 128, 128)
    assert audit.render(im, poly, True)[0].getpixel((4, 13)) == (128, 128, 128)
    with pytest.raises(ValueError):
        audit.render(im, [(0, 1), (20, 1), (2, 2)])


def test_recovery(study):
    audit, rec = study
    g = rec.keyed(RESULTS / "mask_metrics.csv")
    v = rec.keyed(HERE / "ratings.csv")
    base = audit.rows(Path("results/E003/views.csv"))
    results = rec.recovery(base, g, v)
    with (RESULTS / "recovery.csv").open() as f:
        assert list(csv.DictReader(f)) == [
            {k: str(x) for k, x in row.items()} for row in results
        ]
    assert results[-1]["added_pairs"] == 6 and results[-1]["added_specimens"] == 0
    v["12l", "revision"]["uncertain"] = "1"
    assert rec.recovery(base, g, v)[-1]["added_pairs"] == 5


def test_gate_cases(study):
    gate = study[0].load_gate()
    with (RESULTS / "gate.csv").open() as f:
        cases = list(csv.DictReader(f))
    for row in cases:
        values = [float(row[k]) for k in ("width", "fill", "centre", "corner", "peak")]
        assert gate.accept(row["id"][2], values) == bool(int(row["conservative"]))
        assert gate.flags(values) == (row["flags"].split("|") if row["flags"] else [])
