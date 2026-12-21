"""Re-use frozen groups, source crops, encoder vectors and E007 evaluator."""

import json
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E008")
RESULTS = Path("results/E008")
sys.path.insert(0, str(HERE.parent / "E007-depth"))
from freeze import load_features, lock, reviewed  # noqa: E402


def panel():
    records, images = reviewed()
    previous = json.loads(Path("runs/E007/vectors.json").read_text())
    _, old = load_features()
    features = old | previous["vectors"]
    if (
        lock(records) != "861d84fe4260ab9d97f6ee5d537d432deda6138abb873f251376ab3ad800cb6b"
        or previous["lock"] != lock(records)
        or set(features) != set(images)
        or len(images) != 64
    ):
        raise ValueError("Panel or features changed")
    return records, images, features


def variants(im, alpha):
    if alpha.mode != "L" or im.mode != "RGB" or alpha.size != im.size:
        raise ValueError("Mask geometry or mode mismatch")
    binary = alpha.point(lambda x: 255 if x >= 128 else 0)
    return {
        "segmented": Image.composite(im, Image.new("RGB", im.size), binary),
        "silhouette": binary.convert("RGB"),
        "grey": Image.composite(im, Image.new("RGB", im.size, (128,) * 3), binary),
    }
