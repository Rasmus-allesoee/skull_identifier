"""Encode only locked lateral RGB and silhouettes. No network or annotations."""

import json
import signal
from pathlib import Path

from freeze10 import HERE, OUT, lock, reviewed

# isort: split
from masks import MODELS, generate
from PIL import Image, ImageDraw
from study import variants

from skullid.dino import MODEL_SHA, Encoder


def main():
    signal.alarm(600)
    _, _, group, images = reviewed()
    if lock(group) != (HERE / "groups.sha256").read_text().strip():
        raise ValueError("Check groups")
    generate("u2netp", images, OUT / "masks")
    encode = Encoder(Path("runs/E006/dinov2.onnx"))
    data = {}
    sheet = Image.new("RGB", (1200, 160 * ((len(images) + 3) // 4)), "#444")
    for j, (k, im) in enumerate(images.items()):
        with Image.open(OUT / "masks" / (k + ".png")) as alpha:
            shape = variants(im, alpha)["silhouette"]
        data[k] = dict(crop=encode(im), silhouette=encode(shape))
        x, y = j % 4 * 300, j // 4 * 160
        shape.thumbnail((296, 140))
        sheet.paste(shape, (x, y))
        ImageDraw.Draw(sheet).text((x, y + 141), k)
    sheet.save(OUT / "shapes.jpg", quality=96)
    payload = dict(panel=lock(group), model=MODEL_SHA, mask=MODELS["u2netp"], data=data)
    (OUT / "vectors.json").write_text(json.dumps(payload))
    print(len(data), "complete pairs")


if __name__ == "__main__":
    main()
