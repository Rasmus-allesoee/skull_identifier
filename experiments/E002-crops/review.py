"""Generate local visual review panels and box metrics, never training inputs."""

import csv
import sys
from pathlib import Path

from crop import crop
from PIL import Image, ImageDraw
from sample import OUT, images, verify

HERE = Path(__file__).parent


def read_boxes():
    with (HERE / "boxes.csv").open() as f:
        return {key: tuple(map(int, values)) for key, *values in list(csv.reader(f))[1:]}


def metrics(pred, ref):
    if not pred or not any(ref):
        return 0, 0
    x, y, u, v = pred
    a, b, c, d = ref
    inter = max(0, min(c, u) - max(x, a)) * max(0, min(d, v) - max(y, b))
    area = (c - a) * (d - b)
    return inter / area, inter / (area + (u - x) * (v - y) - inter)


def main():
    verify()
    refined = "--refine" in sys.argv
    out = OUT / ("warm" if refined else "base")
    out.mkdir(exist_ok=True, parents=True)
    boxes = read_boxes()
    with (out / "metrics.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["id", "group", "collection", "ref_width", "predicted", "recall", "iou"]
        )
        for i, (key, group, source, _, _, path) in enumerate(images()):
            if i % 12 == 0:
                panel = Image.new("RGB", (1200, 4 * 230), "#333333")
            with Image.open(path) as im:
                ref = tuple(
                    round(n * d / scale)
                    for n, d, scale in zip(boxes[key], im.size * 2, (320, 240) * 2, strict=True)
                )
                pred = crop(im, refined)
                recall, iou = metrics(pred, ref)
                writer.writerow(
                    [
                        key,
                        group,
                        source,
                        ref[2] - ref[0],
                        int(pred is not None),
                        round(recall, 4),
                        round(iou, 4),
                    ]
                )
                x, y = i % 3 * 400, (i % 12) // 3 * 230
                draw = ImageDraw.Draw(panel)
                draw.text((x + 4, y), f"{key}   {recall:.3f}   {iou:.3f}", fill="white")
                if not pred:
                    (out / (key + ".png")).unlink(missing_ok=True)
                if pred:
                    patch = im.crop(pred)
                    patch.save(out / (key + ".png"))
                    patch.thumbnail((395, 207))
                    panel.paste(patch, (x, y + 18))
                if i % 12 == 11:
                    panel.save(out / f"review{i // 12}.png")


if __name__ == "__main__":
    main()
