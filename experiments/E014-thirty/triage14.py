"""Numbered sheets per species, most palate-like thumbnails first, for picking by eye.

triage14.py LABEL... writes runs/E014/triage/<label>.jpg and the numbers behind it. At most
two photographs per observation. Species are shown one at a time and only the view is judged.
"""

import json
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw
from views14 import OUT, leads, stored, thumb

from skullid.whiten import unit

TRIAGE = OUT / "triage"
COLUMNS, LINES, SIDE = 12, 5, 165


def ranked(rows, vectors, model):
    rows = [r for r in rows if thumb(r).name in vectors]
    x = unit(np.array([vectors[thumb(r).name] for r in rows]))
    score = np.c_[x, np.ones(len(x))] @ model
    out, per = [], Counter()
    for i in np.argsort(-score):
        if per[rows[i]["record"]] < 2:
            per[rows[i]["record"]] += 1
            out.append(dict(rows[i], view=round(float(score[i]), 3)))
    return out


if __name__ == "__main__":
    TRIAGE.mkdir(exist_ok=True)
    everything, vectors = list(leads()), stored("views-*.jsonl")
    model = np.load(OUT / "view-model.npy")
    for label in sys.argv[1:]:
        mine = [r for r in everything if r["label"] == label]
        have = sum(thumb(r).name in vectors for r in mine)
        rows = ranked(mine, vectors, model)[: COLUMNS * LINES]
        sheet = Image.new("RGB", (COLUMNS * SIDE, LINES * SIDE), "#333")
        for i, r in enumerate(rows):
            with Image.open(thumb(r)) as im:
                im = im.convert("RGB")
            im.thumbnail((SIDE - 2, SIDE - 2))
            x, y = i % COLUMNS * SIDE, i // COLUMNS * SIDE
            sheet.paste(im, (x, y))
            draw = ImageDraw.Draw(sheet)
            draw.rectangle([x, y, x + 25, y + 12], fill="black")
            draw.text((x + 2, y), str(i), "yellow")
        name = label.replace(" ", "-").lower()
        sheet.save(TRIAGE / f"{name}.jpg", quality=80)
        (TRIAGE / f"{name}.json").write_text(json.dumps(rows))
        print(label, have, "of", len(mine), "ranked, lowest shown", rows[-1]["view"])
