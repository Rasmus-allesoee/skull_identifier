"""Generate masks once and render private review aids."""

import signal

from masks import generate
from PIL import Image, ImageDraw
from study import OUT, panel, variants


def review(images):
    for i, (k, im) in enumerate(images.items()):
        alpha = Image.open(OUT / "masks" / (k + ".png"))
        binary = variants(im, alpha)["silhouette"].getchannel("R")
        contrast = Image.composite(im, Image.new("RGB", im.size, "#007c91"), binary)
        if i % 12 == 0:
            sheet = Image.new("RGB", (1220, 6 * 170), "#333")
        x, y = i % 2 * 610, i % 12 // 2 * 170
        for offset, view in enumerate((im, contrast)):
            thumb = view.copy()
            thumb.thumbnail((300, 150))
            sheet.paste(thumb, (x + offset * 303, y))
        ImageDraw.Draw(sheet).text((x, y + 151), k)
        if i % 12 == 11 or i == len(images) - 1:
            sheet.crop((0, 0, 1220, y + 170)).save(OUT / f"review{i // 12}.jpg", quality=96)


if __name__ == "__main__":
    signal.alarm(600)
    _, images, _ = panel()
    generate("u2netp", images, OUT / "masks")
    review(images)
