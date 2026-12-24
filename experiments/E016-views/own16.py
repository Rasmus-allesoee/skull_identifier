"""The owner's skulls from below, above and the side, a private test. Never a reference.

own16.py prepare CUTOUTS | score [--write]. The same animals as in E014, whose measured lengths are
reused. Images and lengths stay in runs/, only species and answers are published.
"""

import json
import sys
import unicodedata
from pathlib import Path

from mix16 import RESULTS, kin
from PIL import Image

from skullbench.common import write
from skullid.identify import Identifier, answer, load
from skullid.species import SPECIES

E014 = Path(__file__).resolve().parent.parent / "E014-thirty"
sys.path.insert(0, str(E014))
from own14 import FILES, OWN, SIDE  # noqa: E402

HERE = Path("runs/E016/own")
SIDES = dict(below="ventral", above="dorsal", side="lateral")
OLD = Path("runs/models/north-30.npz")
MODEL = Path("runs/models/north-33.npz")
SETS = (("below",), ("above",), ("side",), ("below", "above"), ("below", "side"), ("above", "side"), tuple(SIDES))


def find(files, stem, word):
    """The same skull from another side. File numbers and one spelling differ."""
    name = stem.replace("ventral", word)
    options = (name, name.rpartition("_")[0], name.replace("standskade", "strandskade"))
    return next((files[n] for n in options if n in files), None)


def prepare(folder):
    files = {unicodedata.normalize("NFC", p.stem): p for p in Path(folder).glob("*.png")}
    HERE.mkdir(parents=True, exist_ok=True)
    for stem, spec in FILES.items():
        for side, word in SIDES.items():
            path = find(files, stem, word)
            if path is None:
                print("missing", spec, side)
                continue
            with Image.open(path) as im:
                cut = im.convert("RGBA")
            x0, y0, x1, y1 = cut.getchannel("A").point(lambda a: 255 * (a > 127)).getbbox()
            pad = round(0.06 * max(x1 - x0, y1 - y0))
            box = (max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, cut.width), min(y1 + pad, cut.height))
            black = Image.new("RGBA", cut.size, "black")
            black.alpha_composite(cut)
            out = black.convert("RGB").crop(box)
            out.thumbnail((SIDE, SIDE))
            out.save(HERE / f"{spec}-{side}.png")


def score():
    models = {"E015": load(OLD), "E016": load(MODEL)}
    identifier, table = Identifier(MODEL), []
    for r in json.loads((OWN / "records.json").read_text()):
        vectors = {}
        for side in SIDES:
            path = HERE / f"{r['key']}-{side}.png"
            if path.exists():
                with Image.open(path) as im:
                    vectors[side] = identifier.vector(im.convert("RGB"))
        for arm, (fitted, settings) in models.items():
            for views in SETS:
                if not all(v in vectors for v in views):
                    continue
                for length in ("none", "exact"):
                    mm = None if length == "none" else r["length_mm"]
                    found = answer(fitted, settings, [vectors[v] for v in views], mm)
                    guess, truth = found.species[0][0], r["label"]
                    row = dict(skull=r["key"], arm=arm, views=" + ".join(views), length=length, truth=truth)
                    row |= dict(guess=guess, hit=int(guess == truth), accepted=int(found.listed))
                    row |= dict(family=int(truth in SPECIES and kin(guess) == kin(truth)))
                    table.append(row | dict(listed=int(truth in SPECIES)))
    return table


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare(sys.argv[2])
        sys.exit()
    table = score()
    for arm in ("E015", "E016"):
        for views in SETS:
            name = " + ".join(views)
            mine = [r for r in table if r["arm"] == arm and r["views"] == name]
            known = {n: [r for r in mine if r["listed"] and r["length"] == n] for n in ("none", "exact")}
            away = [r for r in mine if not r["listed"] and r["length"] == "none"]
            print(f"{arm} {name:22}", *(f"{n} {sum(r['hit'] for r in v)}/{len(v)}" for n, v in known.items()),
                  "strangers refused", sum(not r["accepted"] for r in away), "of", len(away),
                  [(r["truth"], r["guess"]) for r in known["none"] if not r["hit"]])
    if "--write" in sys.argv:
        write(RESULTS / "own.csv", table)
