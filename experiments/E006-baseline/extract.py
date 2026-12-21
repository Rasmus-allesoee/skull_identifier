"""One bounded CPU pass over reviewed crops and their corner controls."""

import json
import signal
import time

from panel6 import HERE, OUT, background, checked, fingerprint, read_crop

from skullid.dino import MODEL_SHA, Encoder


def main():
    signal.alarm(600)
    start = time.monotonic()
    records = checked()
    lock = fingerprint(records)
    protocol = (HERE / "protocol.md").read_text()
    if lock not in protocol or MODEL_SHA not in protocol:
        raise ValueError("Frozen experiment changed")
    encoder = Encoder(OUT / "dinov2.onnx")
    features = {}
    for r in records:
        im = read_crop(r)
        features[r["key"]] = {"crop": encoder(im), "background": encoder(background(im))}
    payload = dict(lock=lock, model=MODEL_SHA, features=features)
    (OUT / "vectors.json").write_text(json.dumps(payload))
    print(len(features), "paired features in", round(time.monotonic() - start, 2), "seconds")


if __name__ == "__main__":
    main()
