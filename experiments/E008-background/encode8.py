"""Encode all three frozen views. Refuse mixed or stale mask inputs."""

import hashlib
import json
import signal
from pathlib import Path

from PIL import Image
from study import OUT, panel, variants

from skullid.dino import MODEL_SHA, Encoder


def masks_hash(images):
    h = hashlib.sha256()
    for key in sorted(images):
        h.update((OUT / "masks" / (key + ".png")).read_bytes())
    return h.hexdigest()


if __name__ == "__main__":
    signal.alarm(600)
    _, images, _ = panel()
    encoder = Encoder(Path("runs/E006/dinov2.onnx"))
    data = {}
    for key, im in images.items():
        with Image.open(OUT / "masks" / (key + ".png")) as alpha:
            data[key] = {m: encoder(x) for m, x in variants(im, alpha).items()}
    (OUT / "vectors.json").write_text(
        json.dumps(dict(model=MODEL_SHA, masks=masks_hash(images), data=data))
    )
    print(len(data), "complete triples")
