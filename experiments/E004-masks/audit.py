"""Offline E004: compare only derivative pixels and test the unchanged E003 gate."""

import ast
import csv
import hashlib
import importlib.util
import json
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).parent
OUT = Path("runs/E004")
ROOT = Path("runs/E003")
# Manually centre translated polygons on an anatomically corresponding clean area.
# (source mask, position of top left corner, mirror across vertical axis)
SHAMS = {
    "07l": ("07l", (136, 100), True),
    "13l": ("13l", (662, 445), True),
    "15l": ("15l", (378, 126), False),
    "24l": ("20l", (114, 112), True),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rows(path):
    with path.open() as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def save_table(name, records):
    with (OUT / name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def render(im, points, rectangle=False):
    """Output a native-size binary redaction mask and independent RGB derivative."""
    if len(points) < 3 or any(
        not (0 <= x < im.width and 0 <= y < im.height) for x, y in points
    ):
        raise ValueError("Invalid patch")
    mask = Image.new("L", im.size)
    ImageDraw.Draw(mask).polygon([tuple(p) for p in points], fill=255)
    if rectangle:
        mask.paste(255, mask.getbbox())
    patch = im.copy()
    patch.paste((128, 128, 128), mask=mask)
    return patch, mask


def audit(key, im, points, protected, variant):
    patch, mask = render(im, points, variant == "box")
    path = OUT / f"{key}-{variant}.png"
    mask.save(OUT / f"{key}-{variant}-mask.png")
    patch.save(path)
    with Image.open(path) as derivative:
        delta = ImageChops.difference(im, derivative)
        if Image.composite(Image.new("RGB", im.size), delta, mask).getbbox():
            raise ValueError("Unexpected change outside mask")
    guards = Image.new("L", im.size)
    for i, zone in enumerate(protected):
        drawing = ImageDraw.Draw(guards)
        if i == 0 and key != "15l":
            drawing.polygon([tuple(p) for p in zone], fill=255)
        else:
            drawing.line([tuple(p) for p in zone], fill=255, width=3)
    overlap = ImageChops.multiply(mask, guards).histogram()[255]
    near = ImageChops.multiply(mask.filter(ImageFilter.MaxFilter(5)), guards).histogram()[255]
    area = mask.histogram()[255]
    return dict(
        id=key,
        variant=variant,
        area_px=area,
        crop_pct=round(100 * area / (im.width * im.height), 3),
        dilated_overlap_px=near if protected else "",
        protected_overlap_px=overlap if protected else "",
        outside_changes=0,
    )


def translate(points, origin, flip):
    xs, ys = zip(*points, strict=True)
    return [
        (origin[0] + (max(xs) - x if flip else x - min(xs)), origin[1] + y - min(ys))
        for x, y in points
    ]


def source(r, inputs):
    path = Path("data/previews") / hashlib.sha256(r["url"].encode()).hexdigest()
    if sha(path) != r["sha256"]:
        raise ValueError("Source drift")
    inputs[path] = r["sha256"]
    return Image.open(path)


def checked_crop(key, manifest, inputs):
    r = manifest[key]
    with source(r, inputs) as original:
        im = original.crop(ast.literal_eval(r["box"])).convert("RGB")
    path = ROOT / f"{key}.png"
    inputs[path] = sha(path)
    with Image.open(path) as cached:
        if cached.size != im.size or ImageChops.difference(im, cached.convert("RGB")).getbbox():
            raise ValueError("Crop drift")
    return im


def load_gate():
    spec = importlib.util.spec_from_file_location(
        "gate003", HERE.parent / "E003-triage/gate.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    if (
        sha(ROOT / "manifest.csv")
        != (HERE.parent / "E003-triage/manifest.sha256").read_text().strip()
    ):
        raise ValueError("Changed capture list")
    manifest = rows(ROOT / "manifest.csv")
    regions = json.loads((HERE / "regions.json").read_text())
    refs = rows(HERE.parent / "E003-triage/reference.csv")
    if set(regions) != {k for k, r in refs.items() if r["salvage"] == "mask"}:
        raise ValueError("Unexpected sample")
    gate = load_gate()
    inputs = {}
    scores = []
    controls = []

    def check(key, kind, im):
        values = gate.features(im)
        controls.append(
            dict(
                id=key,
                kind=kind,
                width=im.width,
                height=im.height,
                fill=values[1],
                centre=values[2],
                corner=values[3],
                peak=values[4],
                flags="|".join(gate.flags(values)),
                pixel=int(not gate.flags(values)),
                conservative=int(gate.accept(key[2], values)),
            )
        )

    for key, region in regions.items():
        im = checked_crop(key, manifest, inputs)
        partner = key[:2] + "p"
        if (
            refs[partner]["hazards"] != "none"
            or manifest[partner]["catalog"] != manifest[key]["catalog"]
        ):
            raise ValueError("Missing clean partner")
        check(partner, "clean", checked_crop(partner, manifest, inputs))
        for variant in ["polygon", "box"]:
            scores.append(audit(key, im, region["mask"], region["protected"], variant))
        if "revision" in region:
            scores.append(audit(key, im, region["revision"], region["protected"], "revision"))
    for key, (target, origin, flip) in SHAMS.items():
        path = Path("runs/E002/warm") / f"{key}.png"
        inputs[path] = sha(path)
        with Image.open(path) as im:
            points = translate(regions[target]["mask"], origin, flip)
            scores.append(audit(key, im.convert("RGB"), points, [], "sham"))
    for filename, kind, records in [
        ("jaws.json", "jaw", manifest),
        ("extra.json", "followup", rows(Path("runs/E002/manifest.csv"))),
    ]:
        for name, box in json.loads((HERE / filename).read_text()).items():
            with source(records[name[:3]], inputs) as im:
                coords = tuple(
                    round(n * d / s)
                    for n, d, s in zip(box, im.size * 2, (480, 360) * 2, strict=True)
                )
                jaw = im.crop(coords)
                jaw.save(OUT / f"jaw-{name}.png")
                check(name, kind, jaw)
    if any(sha(p) != digest for p, digest in inputs.items()):
        raise ValueError("Input changed")
    print("Unchanged inputs", len(inputs))
    fingerprint = hashlib.sha256("".join(sorted(inputs.values())).encode()).hexdigest()
    if fingerprint != (HERE / "inputs.sha256").read_text().strip():
        raise ValueError("Review input changed")
    save_table("mask_metrics.csv", scores)
    save_table("gate.csv", controls)


if __name__ == "__main__":
    main()
