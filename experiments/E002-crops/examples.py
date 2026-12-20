"""Render local, annotated QA comparisons from reviewed crops. Never use as model inputs."""

from PIL import Image, ImageDraw, ImageFont
from sample import OUT, verify


def main():
    verify()
    sheet = Image.new("RGB", (1080, 1100), "#182026")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=23)
    label = ImageFont.load_default(size=17)
    draw.text((20, 16), "E002    /    Crop review", font=title, fill="white")
    examples = [
        ("12p", "Tamias sibiricus", "A barcode wins", "Teeth recovered"),
        ("14l", "Martes martes", "Number on the mandible", "Same marking survives"),
        ("18p", "Martes martes", "Jaw instead of cranium", "Still a false positive"),
        ("23l", "Vulpes vulpes", "Species label instead of bone", "Cardboard still wins"),
    ]
    for i, (key, name, a, b) in enumerate(examples):
        y = 60 + i * 260
        for j, (method, note) in enumerate([("base", a), ("warm", b)]):
            x = 20 + 530 * j
            draw.text((x, y), f"{key}   {name}   /   {method}", font=label, fill="#85d4d0")
            draw.text((x, y + 22), note, font=label, fill="white")
            with Image.open(OUT / method / (key + ".png")) as im:
                im.thumbnail((500, 190))
                sheet.paste(im, (x, y + 49))
    sheet.save(OUT / "examples.png")


if __name__ == "__main__":
    main()
