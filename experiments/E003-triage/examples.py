"""Make a local comparison of review outcomes. No training assets are produced."""

from evaluate import OUT
from PIL import Image, ImageDraw, ImageFont


def main():
    panel = Image.new("RGB", (1080, 1100), "#182026")
    draw = ImageDraw.Draw(panel)
    font = ImageFont.load_default(size=20)
    for i, (key, title) in enumerate(
        [
            ("07l", "07l   Small number on the braincase"),
            ("07p", "07p   Clean partner retained"),
            ("13l", "13l   Writing below the teeth"),
            ("13p", "13p   Clean partner retained"),
            ("16l", "16l   Pixel rule passed a species card"),
            ("16p", "16p   Conservative rule passed major damage"),
            ("19p", "19p   Conservative rule passed posterior loss"),
            ("02p", "02p   First review held this useful tiny crop"),
        ]
    ):
        x = i % 2 * 540 + 15
        y = i // 2 * 275 + 7
        draw.text((x, y), title, fill="#9adcd8", font=font)
        with Image.open(OUT / (key + ".png")) as im:
            im.thumbnail((510, 235))
            panel.paste(im, (x, y + 30))
    panel.save(OUT / "examples.png")


if __name__ == "__main__":
    main()
