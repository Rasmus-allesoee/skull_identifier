"""From scored thumbnails to numbered crop sheets, one photograph per finder and species.

select15.py list | fetch A/B | crop A/B | sheets [LABEL...]. A new list leaves out what an earlier
round reviewed. The crop comes from the saliency mask and
is what the identifier itself would see. Species are shown one at a time and only the view, the
crop and an obvious wrong animal are judged.
"""

import glob
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from leads15 import LATE, TAXA
from PIL import Image, ImageDraw, ImageOps
from views15 import LEADS, MODEL, OUT, extra, vectors

from skullaudit import views
from skullbench.common import rows as rows_of
from skullid.crop import Masker, propose

HERE = Path(__file__).resolve().parent
FULL = Path("data/previews/e015-full")
SHEETS = OUT / "sheets"
LEAST = 0.1  # view score below which nothing is looked at
MOST = 150  # photographs per listed species
OTHERS = 20  # photographs per species off the list
COLUMNS, LINES, SIDE = 12, 8, 160


def best(rows, model, found, least=LEAST, most=MOST):
    """The best photograph of each finder and species, best view first, late uploads preferred."""
    rows = [r for r in rows if views.name(r["thumb"]) in found]
    score = views.score(model, np.array([found[views.name(r["thumb"])] for r in rows]))
    one = {}
    for i in np.argsort(-score):
        r = dict(rows[i], view=round(float(score[i]), 3))
        # A late record beats an early one by the same finder, since only it can be a test.
        key = r["label"], r["catalog"]
        old = one.get(key)
        if r["view"] >= least and (old is None or (old["created"] < LATE <= r["created"])):
            one[key] = r
    out, count = [], Counter()
    for r in sorted(one.values(), key=lambda r: (r["label"], -r["view"])):
        count[r["label"]] += 1
        if count[r["label"]] <= (most if r["label"] in TAXA else OTHERS):
            out.append(dict(r, n=count[r["label"]]))
    return out


def rounds():
    """{round: photographs shown in it}."""
    paths = sorted(OUT.glob("list-*.json"))
    return {int(p.stem.split("-")[1]): json.loads(p.read_text()) for p in paths}


def reviewed():
    """Records already judged, and finders whose skull of a species was kept."""
    path = HERE / "review.csv"
    done = rows_of(path) if path.exists() else []
    by = {(r["label"], r["record"]): r["catalog"] for mine in rounds().values() for r in mine}
    records = {(d["label"], d["record"]) for d in done}
    return records, {(k[0], by[k]) for k in records} if done else set()


def file(r):
    return FULL / views.name(r["url"])


def full(r):
    with Image.open(file(r)) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def boxes():
    found = {}
    for path in glob.glob(str(OUT / "boxes-*.json")):
        found |= json.loads(Path(path).read_text())
    return found


def crop(rows, part):
    """Suggested boxes, saved every fifty photographs so an interrupted run resumes."""
    path = OUT / f"boxes-{part}.json"
    mine, known = json.loads(path.read_text()) if path.exists() else {}, boxes()
    masker = Masker()
    for i, r in enumerate(rows):
        if r["url"] not in known and file(r).exists():
            try:
                mine[r["url"]] = propose(full(r), masker)
            except OSError:
                continue
        if i % 50 == 49:
            path.write_text(json.dumps(mine))
    path.write_text(json.dumps(mine))


def draw(rows, found, stem):
    for n in range(0, len(rows), COLUMNS * LINES):
        mine = rows[n : n + COLUMNS * LINES]
        lines = -(-len(mine) // COLUMNS)
        sheet = Image.new("RGB", (COLUMNS * SIDE, lines * SIDE), "#444")
        for i, r in enumerate(mine):
            im = full(r).crop(found[r["url"]])
            im.thumbnail((SIDE - 4, SIDE - 4))
            x, y = i % COLUMNS * SIDE, i // COLUMNS * SIDE
            sheet.paste(im, (x, y))
            ink = "cyan" if r["created"] >= LATE else "yellow"
            pen = ImageDraw.Draw(sheet)
            pen.rectangle([x, y, x + 24, y + 12], fill="black")
            pen.text((x + 2, y), str(r["n"]), ink)
        sheet.save(SHEETS / f"{stem}-{n // (COLUMNS * LINES)}.jpg", quality=82)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "list":
        records, finders = reviewed()
        pool = [
            r
            for r in json.loads(LEADS.read_text()) + extra()
            if (r["label"], r["record"]) not in records and (r["label"], r["catalog"]) not in finders
        ]
        rows = best(pool, np.load(MODEL), vectors())
        done = {int(d["round"]) for d in rows_of(HERE / "review.csv")} if records else {0}
        path = OUT / f"list-{max(done) + 1}.json"
        path.write_text(json.dumps(rows))
        count = defaultdict(Counter)
        for r in rows:
            count[r["label"]]["all"] += 1
            count[r["label"]]["late"] += r["created"] >= LATE
            count[r["label"]]["sure"] += r["view"] >= 0.8
        print(path.name, len(rows), {k: tuple(v.values()) for k, v in count.items()})
        sys.exit()
    rows = rounds()[max(rounds())]
    if mode in ("fetch", "crop"):
        part, parts = map(int, sys.argv[2].split("/"))
        if mode == "fetch":
            print("missing", views.fetch([r["url"] for r in rows][part::parts], FULL, most=200))
        else:
            start = time.time()
            crop(rows[part::parts], part)
            print(len(boxes()), "boxes", round(time.time() - start), "s")
    else:
        SHEETS.mkdir(exist_ok=True)
        found = boxes()
        for label in sys.argv[2:] or sorted({r["label"] for r in rows}):
            mine = [r for r in rows if r["label"] == label and r["url"] in found]
            draw(mine, found, label.replace(" ", "-").lower())
            print(label, len(mine))
