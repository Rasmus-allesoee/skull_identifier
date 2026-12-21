"""E005 keeps correlated errors and useful coverage separate."""

import importlib
from pathlib import Path

from PIL import Image, ImageDraw


def test_jaw_screen(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E005-jaws").resolve()))
    model = importlib.import_module("symmetry")
    im = Image.new("RGB", (128, 96))
    assert model.symmetry(im) == 0
    draw = ImageDraw.Draw(im)
    draw.rectangle((4, 24, 123, 71), fill="white")
    assert model.symmetry(im) == 1
    draw.rectangle((0, 48, 31, 95), fill="black")
    assert model.symmetry(im) < 0.55
    assert model.screen(True, 0.55)
    assert not model.screen(False, 1)


def test_jaw_specimens(monkeypatch):
    monkeypatch.syspath_prepend(str(Path("experiments/E005-jaws").resolve()))
    audit = importlib.import_module("jaw_audit")
    items = [
        dict(specimen="01", status=status, passed=i)
        for status in ("single", "clean")
        for i in [1, 1, 0]
    ]
    result = audit.summary(items, "passed")
    assert result["passed_unsafe"] == 2
    assert result["passed_unsafe_specimens"] == 1
    assert result["lost"] == 1
    assert result["lost_specimens"] == 0
