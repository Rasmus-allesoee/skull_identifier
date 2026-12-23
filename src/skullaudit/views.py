"""Order thumbnails by how likely they show a skull from below, before anyone looks at them.

DINOv2-S describes each thumbnail and a small logistic model scores the view. It never sees a
species name, and people still decide which photographs count.
"""

import json
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from skullbench.common import digest
from skullid.encoders import IMAGENET
from skullid.whiten import unit

BATCH = 40  # files per connection, which is quicker and lighter on the server
SCALE = 5.0


def name(url):
    return digest(url)


def fetch(urls, folder, most=100):
    """Download what is missing. The timeout belongs to the whole batch."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    todo = [u for u in dict.fromkeys(urls) if not (folder / name(u)).exists()]
    for n in range(0, len(todo), BATCH):
        cmd = [
            "curl",
            "-sSL",
            "--fail",
            "--parallel",
            "--parallel-max",
            "6",
            "--max-time",
            str(most),
        ]
        for u in todo[n : n + BATCH]:
            cmd += [u, "-o", str(folder / name(u))]
        subprocess.run(cmd, capture_output=True)
        time.sleep(0.2)
    return sum(not (folder / name(u)).exists() for u in set(urls))


def stored(paths):
    """Vectors by file name from earlier runs."""
    names, found = [], []
    for path in paths:
        for line in Path(path).open():
            r = json.loads(line)
            names.append(r["name"])
            found.append(np.array(r["x"], dtype=np.float32))
    return dict(zip(names, found, strict=True))


def embed(paths, store, done, encode):
    """Append one vector per readable thumbnail that has none yet."""
    with Path(store).open("a") as f:
        for p in paths:
            if p.name in done or not p.exists():
                continue
            try:
                with Image.open(p) as im:
                    x = unit(np.array(encode(im.convert("RGB"))))
            except OSError:
                continue
            f.write(json.dumps(dict(name=p.name, x=[round(float(v), 4) for v in x])) + "\n")


def train(x, y, weight, amount=10.0, rounds=40):
    """Logistic regression by Newton steps. The last number is the offset."""
    x = np.c_[unit(x) * SCALE, np.ones(len(x))]
    keep = amount * np.eye(x.shape[1])
    keep[-1, -1] = 1e-6
    b = np.zeros(x.shape[1])
    for _ in range(rounds):
        p = 1 / (1 + np.exp(-x @ b))
        slope = x.T @ (weight * (p - y)) + keep @ b
        step = np.linalg.solve((x.T * (weight * p * (1 - p) + 1e-9)) @ x + keep, slope)
        b -= step
        if abs(step).max() < 1e-6:
            break
    return b


def score(model, x):
    """Chance that a photograph shows the wanted view, on the scale of its training set."""
    return 1 / (1 + np.exp(-(unit(np.asarray(x)) * SCALE @ model[:-1] + model[-1])))


class Glance:
    """DINOv2-S in batches. At 112 pixels it is several times quicker and still spots bones."""

    def __init__(self, path, threads=1, side=112):
        import onnxruntime as ort

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(path), options, providers=["CPUExecutionProvider"]
        )
        self.input, self.side = self.session.get_inputs()[0].name, side

    def __call__(self, images):
        batch = []
        for im in images:
            size = (self.side, self.side)
            small = ImageOps.pad(im, size, method=Image.Resampling.BICUBIC, color="black")
            values = (np.asarray(small, np.float32) / 255 - IMAGENET[0]) / IMAGENET[1]
            batch.append(values.transpose(2, 0, 1))
        return self.session.run(None, {self.input: np.stack(batch).astype(np.float32)})[0][:, 0]


def glance(paths, store, done, encode, batch=16):
    """Append quick vectors for thumbnails that have none yet."""
    todo = [p for p in paths if p.name not in done and p.exists()]
    with Path(store).open("a") as f:
        for n in range(0, len(todo), batch):
            names, images = [], []
            for p in todo[n : n + batch]:
                try:
                    with Image.open(p) as im:
                        images.append(im.convert("RGB"))
                    names.append(p.name)
                except OSError:
                    continue
            if images:
                for k, x in zip(names, unit(encode(images)), strict=True):
                    f.write(json.dumps(dict(name=k, x=[round(float(v), 4) for v in x])) + "\n")
