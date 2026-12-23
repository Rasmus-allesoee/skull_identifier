"""The owner's skulls, a private test of careful photographs. Never a reference.

own14.py prepare CUTOUTS ORIGINALS SPECIMENS crops each skull seen from below twice, cut out
on black and, where the photograph was never moved, from that photograph. own14.py score OUT
[MODEL] names them with the finished command, with and without the measured length. Images,
places and measurements stay in runs/, only species and answers are published in OUT.
"""

import json
import sys
import unicodedata
from pathlib import Path

import numpy as np
from naturalis14 import OUT
from PIL import Image, ImageOps

from skullbench.common import digest, write
from skullbench.north import THIRTY as SPECIES
from skullid.identify import Identifier, answer
from skullid.species import family

OWN = OUT / "own"
MODEL = Path("runs/models/north-30.npz")
SIDE = 1600
# Cut-out file stem to specimen record. Birds and the porpoise are not on the list.
FILES = {
    "cat_ventral_1": "SPEC-0003",
    "hare_ventral_1": "SPEC-0007",
    "martes_foina_ventral_1": "SPEC-0008",
    "meles_ventral_1": "SPEC-0009",
    "meles_ventral_3": "SPEC-0010",
    "mustela_ventral_1": "SPEC-0012",
    "seal_ventral_1": "SPEC-0013",
    "seal_ventral_6": "SPEC-0014",
    "seal_med_ventral_7": "SPEC-0015",
    "mole_ventral_1": "SPEC-0016",
    "vulpes_ventral_5": "SPEC-0018",
    "mårhund_ventral_1": "SPEC-0001",
    "mårhund_ventral_3": "SPEC-0020",
    "marsvin_ventral_1": "SPEC-0019",
    "alk_ventral_1": "SPEC-0002",
    "gavia_ventral_1": "SPEC-0004",
    "standskade_ventral_1": "SPEC-0005",
    "måge_ventral_4": "SPEC-0006",
    "sule_ventral_2": "SPEC-0011",
    "lomvie_ventral_1": "SPEC-0017",
}


def small(im, side=300):
    im = im.copy()
    im.thumbnail((side, side))
    return im


def source_of(cutout, originals):
    """The photograph whose pixels agree with the cut-out, and how far apart they are."""
    little = small(cutout)
    a = np.asarray(little, dtype=float)
    on = a[..., 3] > 200
    best = (np.inf, None)
    for path, im in originals.items():
        if im.size != little.size:
            continue
        gap = np.abs(np.asarray(im, dtype=float)[on] - a[..., :3][on]).mean()
        best = min(best, (float(gap), path), key=lambda x: x[0])
    return best


def score(out, model=MODEL):
    """Every skull once per photograph and length condition, in the order of the records."""
    identifier, table = Identifier(model), []
    for r in json.loads((OWN / "records.json").read_text()):
        for name in r["inputs"]:
            with Image.open(OWN / f"{r['key']}-{name}.png") as im:
                vector = identifier.vector(im.convert("RGB"))
            for how in ("none", "exact", "rough"):
                mm = None if how == "none" else r["length_mm"]
                kind = "exact" if how == "none" else how
                found = answer(identifier.fitted, identifier.settings, vector, mm, kind)
                guess, share = found.species[0]
                listed = r["label"] in SPECIES
                row = dict(skull=r["key"], input=name, length=how, truth=r["label"], guess=guess)
                row |= dict(hit=int(guess == r["label"]), second=found.species[1][0])
                kin = listed and family(guess) == family(r["label"])
                row |= dict(family=int(kin), share=share, accepted=int(found.listed))
                table.append(row | dict(listed=int(listed)))
    write(out, table)
    for name in ("cutout", "photo"):
        for how in ("none", "exact", "rough"):
            mine = [r for r in table if (r["input"], r["length"]) == (name, how)]
            known = [r for r in mine if r["listed"]]
            print(name, how, sum(r["hit"] for r in known), "of", len(known), "family",
                  sum(r["family"] for r in known), "wrong",
                  [(r["truth"], r["guess"]) for r in known if not r["hit"]])
    away = [r for r in table if not r["listed"] and r["length"] == "none"]
    print("strangers", [(r["truth"], r["guess"], r["accepted"]) for r in away])


if __name__ == "__main__":
    if sys.argv[1] == "score":
        score(*map(Path, sys.argv[2:]))
        sys.exit()
    cutouts, originals, specimens = map(Path, sys.argv[2:5])
    OWN.mkdir(parents=True, exist_ok=True)
    found = {unicodedata.normalize("NFC", p.stem): p for p in cutouts.glob("*.png")}
    previews = {}
    for p in originals.iterdir():
        if p.suffix.lower() in (".jpg", ".jpeg"):
            with Image.open(p) as im:
                im.draft("RGB", (600, 600))
                previews[p] = small(ImageOps.exif_transpose(im).convert("RGB"))
    table = []
    for stem, spec in FILES.items():
        record = json.loads((specimens / f"{spec}.json").read_text())
        with Image.open(found[stem]) as im:
            cut = im.convert("RGBA")
        x0, y0, x1, y1 = cut.getchannel("A").point(lambda a: 255 * (a > 127)).getbbox()
        pad = round(0.06 * max(x1 - x0, y1 - y0))
        box = (max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, cut.width), min(y1 + pad, cut.height))
        black = Image.new("RGBA", cut.size, "black")
        black.alpha_composite(cut)
        gap, path = source_of(cut, previews)
        images = dict(cutout=black.convert("RGB").crop(box))
        if path and gap < 12:
            with Image.open(path) as im:
                photo = ImageOps.exif_transpose(im).convert("RGB")
            k = photo.width / cut.width
            images["photo"] = photo.crop([round(v * k) for v in box])
        for name, im in images.items():
            im.thumbnail((SIDE, SIDE))
            im.save(OWN / f"{spec}-{name}.png")
        length = record["measurements"]["skull_length_mm"]["value"]
        row = dict(key=spec, label=record["species_name"], length_mm=length, inputs=sorted(images))
        row |= dict(age=record.get("age_class", ""), gap=round(gap, 1), original=path.name if path else "")
        table.append(row | dict(pixels={n: digest(im.tobytes()) for n, im in images.items()}))
        print(spec, record["species_name"], length, sorted(images), round(gap, 1))
    (OWN / "records.json").write_text(json.dumps(table, indent=1))
