"""Generate private diagnostic sheets and paired embeddings from locked crops."""

import json
import signal
from pathlib import Path

from freeze9 import HERE, OUT, prepare

# isort: split
from masks import MODELS, generate
from PIL import Image, ImageDraw
from study import variants

from skullid.dino import MODEL_SHA, Encoder


def main():
    signal.alarm(600)
    *_, images, fingerprint = prepare()
    if fingerprint != (HERE / "groups.sha256").read_text().strip():
        raise ValueError("Panel drift")
    generate("u2netp", images, OUT / "masks")
    encoder = Encoder(Path("runs/E006/dinov2.onnx"))
    data = {}
    for i, (key, im) in enumerate(images.items()):
        with Image.open(OUT / "masks" / (key + ".png")) as alpha:
            shape = variants(im, alpha)["silhouette"]
        data[key] = dict(crop=encoder(im), silhouette=encoder(shape))
        if i % 14 == 0:
            sheet = Image.new("RGB", (1200, 7 * 186), "#333")
        x, y = i % 2 * 600, i % 14 // 2 * 186
        for offset, view in [(0, im), (300, shape)]:
            small = view.copy()
            small.thumbnail((295, 166))
            sheet.paste(small, (x + offset, y))
        ImageDraw.Draw(sheet).text((x, y + 167), key)
        if i % 14 == 13 or i + 1 == len(images):
            sheet.save(OUT / f"masks{i // 14}.jpg", quality=95)
    payload = dict(panel=fingerprint, model=MODEL_SHA, mask=MODELS["u2netp"], data=data)
    (OUT / "vectors.json").write_text(json.dumps(payload))
    print(len(data), "pairs")


if __name__ == "__main__":
    main()
