"""Local annotation grids. Reference coordinates use a 320 by 240 normalized frame."""

from PIL import Image, ImageDraw
from sample import OUT, images


def main():
    for i, (key, _, _, _, _, path) in enumerate(images()):
        if i % 12 == 0:
            sheet = Image.new("RGB", (4 * 320, 3 * 240), "white")
        if not path.exists():
            break
        with Image.open(path) as src:
            im = src.convert("RGB").resize((320, 240))
        draw = ImageDraw.Draw(im, "RGBA")
        for x in range(0, 320, 40):
            draw.line((x, 0, x, 240), fill=(255, 50, 100, 75))
            draw.text((x, 0), str(x), fill="red")
        for y in range(0, 240, 40):
            draw.line((0, y, 320, y), fill=(255, 50, 100, 75))
            draw.text((0, y), str(y), fill="red")
        draw.rectangle((0, 224, 29, 239), fill="white")
        draw.text((1, 225), key, fill="black")
        sheet.paste(im, (320 * (i % 4), 240 * ((i % 12) // 4)))
        if i % 12 == 11:
            sheet.save(OUT / f"grid{i // 12}.png")


if __name__ == "__main__":
    main()
