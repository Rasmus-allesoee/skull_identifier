"""Teach the picker that finds the cranium in a museum photograph.

cards17.py parts N cuts N photographs into pieces and draws them. cards17.py picker learns from cranium.csv, where a
person marked the crania, tests itself on photographs it did not learn from and writes picker.npz.
"""

import csv
import io
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from skullbench import cards
from skullbench.photos import index, read

HERE = Path(__file__).resolve().parent
OUT, UPLOAD = Path("runs/E017/museum-parts"), Path("runs/E017/upload")
PHOTOS, TOOLS = UPLOAD / "museum-photos", UPLOAD / "tools"
ENCODER = Path("runs/E006/dinov2.onnx")


def setup():
    global model, where
    from skullid.encoders import Encoder

    model = Encoder("dinov2-s", ENCODER, 1)
    where = {Path(k).stem: v for k, v in index(PHOTOS).items()}


def one(name):
    with Image.open(io.BytesIO(read(where[name]))) as im:
        found = list(cards.pieces(im.convert("RGB")))
    return [dict(id=name, box=box) for _, box in found], [model(crop) for crop, _ in found], [crop for crop, _ in found]


def parts(many):
    names = [r["id"] for r in csv.DictReader((UPLOAD / "museum/museum.csv").open())]
    rows, vectors, crops = [], [], []
    with ProcessPoolExecutor(5, initializer=setup) as pool:
        for some, x, small in pool.map(one, names[:: len(names) // many], chunksize=8):
            rows, vectors, crops = rows + some, vectors + x, crops + small
    (OUT / "trial.json").write_text(json.dumps(rows))
    np.save(OUT / "trial.npy", np.array(vectors, np.float32))
    across, side = 16, 118
    for start in range(0, len(rows), 208):
        page = Image.new("RGB", (across * side, 13 * side), "white")
        draw = ImageDraw.Draw(page)
        for n, im in enumerate(crops[start : start + 208]):
            im.thumbnail((side - 4, side - 4))
            x, y = n % across * side, n // across * side
            page.paste(im, (x, y))
            draw.rectangle([x, y, x + 26, y + 11], fill="black")
            draw.text((x + 2, y), str(start + n), fill="yellow")
        page.save(OUT / f"trial-{start // 208}.jpg", quality=88)
    print(len(rows), "pieces")


def learn(x, y, pull=1e-3, rounds=3000):
    """Two-class layer with both classes equally heavy."""
    w, b, speed, lift = np.zeros(x.shape[1]), 0.0, np.zeros(x.shape[1]), 0.0
    weight = np.where(y, 0.5 / y.sum(), 0.5 / (~y).sum())
    for _ in range(rounds):
        gap = weight * (1 / (1 + np.exp(-(x @ w + b))) - y)
        speed, lift = 0.9 * speed + x.T @ gap + pull * w, 0.9 * lift + gap.sum()
        w, b = w - 2 * speed, b - 2 * lift
    return w, b


def picker():
    rows = json.loads((OUT / "trial.json").read_text())
    marked = {(r["id"], *(int(r[k]) for k in ("x0", "y0", "x1", "y1"))): r["cranium"] == "1" for r in csv.DictReader((HERE / "cranium.csv").open())}
    y = np.array([marked[r["id"], *r["box"]] for r in rows])
    ids, x = np.array([r["id"] for r in rows]), np.load(OUT / "trial.npy")
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    names = np.unique(ids)
    fold = dict(zip(np.random.default_rng(0).permutation(names), np.arange(len(names)) % 5, strict=True))
    fold, score = np.array([fold[i] for i in ids]), np.zeros(len(y))
    for k in range(5):
        w, b = learn(x[fold != k], y[fold != k])
        score[fold == k] = x[fold == k] @ w + b
    chance = 1 / (1 + np.exp(-score))
    print(len(y), "pieces", int(y.sum()), "crania, right on unseen photographs", ((chance > 0.5) == y).mean().round(3))
    best = [m[chance[m].argmax()] for m in (np.flatnonzero(ids == i) for i in names)]
    for sure in (0.5, 0.7, cards.SURE, 0.9):
        kept = [j for j in best if chance[j] >= sure]
        print("sure", sure, "photographs kept", len(kept), "of", len(names), "not a clean cranium", sum(not y[j] for j in kept))
    w, b = learn(x, y)
    np.savez(TOOLS / "picker.npz", w=w.astype(np.float32), b=np.float32(b))
    shutil.copy(ENCODER, TOOLS / "dinov2-s.onnx")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    parts(int(sys.argv[2])) if sys.argv[1] == "parts" else picker()
