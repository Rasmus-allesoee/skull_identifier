"""Embed locked crops as photographed and with the snout turned left. No network."""

import json
import signal
import sys
from multiprocessing import Pool
from pathlib import Path

from freeze11 import HERE, OUT, reviewed, upright

from skullbench.common import lock
from skullbench.masks import U2NETP_SHA, Masker, silhouette
from skullid.dino import MODEL_SHA, Encoder


def work(items):
    encode, mask = Encoder(Path("runs/E006/dinov2.onnx")), Masker()
    (OUT / "masks").mkdir(exist_ok=True)
    data = {}
    for r, im in items:
        shape = silhouette(mask(im))
        shape.save(OUT / "masks" / (r["key"] + ".png"))
        row = dict(rgb=encode(im), shape=encode(shape))
        if r["snout"] != "left":
            row |= dict(
                rgb_left=encode(upright(im, r["snout"])),
                shape_left=encode(upright(shape, r["snout"])),
            )
        data[r["key"]] = row
    return data


if __name__ == "__main__":
    signal.alarm(600)
    _, keep, images = reviewed()
    if lock(keep) != (HERE / "groups.sha256").read_text().strip():
        raise ValueError("Panel drift")
    items = [(r, images[r["key"]]) for r in keep]
    workers = int(sys.argv[1]) if sys.argv[1:] else 2
    with Pool(workers) as pool:
        parts = pool.map(work, [items[i::workers] for i in range(workers)])
    data = {k: v for part in parts for k, v in part.items()}
    payload = dict(panel=lock(keep), model=MODEL_SHA, mask=U2NETP_SHA, data=data)
    (OUT / "vectors.json").write_text(json.dumps(payload))
    print(len(data), "skulls")
