"""Private cache for the new groups only."""

import json
import signal
from pathlib import Path

from freeze import HERE, OUT, background, lock, reviewed

from skullid.dino import MODEL_SHA, Encoder


def verify(records):
    if lock(records) != (HERE / "groups.sha256").read_text().strip():
        raise ValueError("Frozen groups changed")


if __name__ == "__main__":
    signal.alarm(600)
    records, images = reviewed()
    verify(records)
    encoder = Encoder(Path("runs/E006/dinov2.onnx"))
    vectors = {
        key: dict(crop=encoder(im), background=encoder(background(im)))
        for key, im in images.items()
        if key.startswith("7-")
    }
    (OUT / "vectors.json").write_text(
        json.dumps(dict(model=MODEL_SHA, lock=lock(records), vectors=vectors))
    )
    print(len(vectors), "new pairs of vectors")
