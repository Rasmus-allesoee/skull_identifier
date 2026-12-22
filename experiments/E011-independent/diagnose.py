"""Post hoc checks on the transfer drop. Exploratory, never used for selection."""

import json
import signal
from pathlib import Path

import numpy as np
from freeze11 import OUT, reviewed
from PIL import Image, ImageOps
from score11 import FAMILY, RESULTS, load

from skullbench.common import write
from skullid.dino import Encoder

LABELS = sorted(FAMILY)
FOX = "Vulpes vulpes"


def unit(a):
    return a / np.linalg.norm(a, axis=-1, keepdims=True)


def padded(im):
    """Bank crops keep a small margin. Test whether tight crops explain the drop."""
    dx, dy = round(im.width * 0.05), round(im.height * 0.05)
    return ImageOps.expand(im, (dx, dy), fill="black")


def shrunk(im):
    """Match the resolution of the smallest field crops."""
    small = im.copy()
    small.thumbnail((224, 224), Image.Resampling.BICUBIC)
    return small


def variants(keep, images):
    path = OUT / "diagnostic.json"
    if not path.exists():
        encode = Encoder(Path("runs/E006/dinov2.onnx"))
        chosen = {r["key"]: images[r["key"]] for r in keep if r["kind"] == "collection"}
        data = {
            k: dict(pad=encode(padded(im)), small=encode(shrunk(im)))
            for k, im in chosen.items()
        }
        path.write_text(json.dumps(data))
    return json.loads(path.read_text())


def classify(train, y, queries, centre=None, neighbours=None):
    """Cosine class prototypes, optionally after removing a mean, or nearest specimens."""
    if centre is not None:
        train, queries = train - centre[0], queries - centre[1]
    train, queries = unit(train), unit(queries)
    if neighbours:
        order = np.argsort(-(queries @ train.T), axis=1)[:, :neighbours]
        return [max(LABELS, key=lambda k: (sum(y[j] == k for j in o), k)) for o in order]
    centres = unit(np.stack([train[y == k].sum(0) for k in LABELS]))
    return [LABELS[i] for i in np.argmax(queries @ centres.T, axis=1)]


if __name__ == "__main__":
    signal.alarm(120)
    reference, features, keep, poses = load()
    _, _, images = reviewed()
    extra = variants(keep, images)
    y = np.array([r["label"] for r in reference])
    bank = np.array([features[r["key"]]["rgb"] for r in reference])
    bank = unit(bank)
    rows = []

    def report(name, subset, predicted):
        cells = {}
        for r, p in zip(subset, predicted, strict=True):
            cells.setdefault(r["label"], []).append(p == r["label"])
        false = sum(p == FOX != r["label"] for r, p in zip(subset, predicted, strict=True))
        for label, hits in cells.items():
            rows.append(
                dict(check=name, truth=label, n=len(hits), correct=sum(hits), false_fox=false)
            )
        print(
            f"{name:34}",
            {k[:11]: f"{sum(v)}/{len(v)}" for k, v in cells.items()},
            "false fox",
            false,
        )

    for kind in ("collection", "field"):
        subset = [r for r in keep if r["kind"] == kind]
        q = unit(np.array([poses["photographed"][r["key"]]["rgb"] for r in subset]))
        report(kind + " reference", subset, classify(bank, y, q))
        report(kind + " nearest skull", subset, classify(bank, y, q, neighbours=1))
        report(kind + " bank mean removed", subset, classify(bank, y, q, (bank.mean(0),) * 2))
        report(
            kind + " each mean removed", subset, classify(bank, y, q, (bank.mean(0), q.mean(0)))
        )
        if kind == "collection":
            for name in ("pad", "small"):
                v = unit(np.array([extra[r["key"]][name] for r in subset]))
                report(f"{kind} {name}", subset, classify(bank, y, v))
        # How far do new photographs sit from the bank compared with bank skulls?
        print("   mean nearest similarity", round(float((q @ bank.T).max(1).mean()), 3))
    s = bank @ bank.T
    np.fill_diagonal(s, -1)
    print("   within bank            ", round(float(s.max(1).mean()), 3))
    write(RESULTS / "diagnostics.csv", rows)
