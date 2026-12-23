"""Tell from below, from above and from the side apart, before anyone looks for species.

views16.py fetch A/B | embed A/B | sample N | learn | count. DINOv2-S describes each thumbnail and
one small logistic model per view scores it, as in E015. It never sees a species name. The
examples are palates picked in E013 to E015 and thumbnails labelled by eye in views.csv.
"""

import glob
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from leads16 import OUT, POOL, thumb
from PIL import Image, ImageDraw

from skullaudit import views
from skullbench import sets
from skullbench.common import digest, rows
from skullbench.features import WEIGHTS

HERE = Path(__file__).resolve().parent
THUMBS = Path("data/previews/e016-thumbs")
SEEN = HERE / "views.csv"  # name of the thumbnail and the view a person gave it
VIEWS = ("below", "above", "side")
LETTER = dict(b="below", a="above", s="side", f="front", x="none")
OLD = ("runs/E014/views-*.jsonl", "runs/E015/views-*.jsonl", "runs/E016/views-*.jsonl")
COLUMNS, LINES, SIDE = 12, 8, 160


def pool():
    return json.loads(POOL.read_text())


def file(r):
    return digest(r["thumb"])


def vectors():
    return views.stored([p for pattern in OLD for p in sorted(glob.glob(pattern))])


def palates():
    """Photographs reviewed as seen from below, by label, record and place in the record."""
    found = set()
    for s in ("fresh-palatal-v1", "north-references-v1", "north-confirmation-v1", "strangers-tuning-v1",
              "strangers-confirmation-v1", "deep-references-v1", "deep-confirmation-v1",
              "outside-references-v1", "outside-confirmation-v1"):  # fmt: skip
        for r in sets.records_of(s):
            if r.get("kind") == "field":
                found.add((r["label"], str(r["record"])[-6:], int(r["photo"])))
    return found


def labelled():
    """{thumbnail: view} from the sheets, with the palates of earlier experiments."""
    below = palates()
    found = {file(r): "below" for r in pool() if (r["label"], r["record"][-6:], r["photo"]) in below}
    if SEEN.exists():
        found |= {d["name"]: d["view"] for d in rows(SEEN)}
    return found


def learn():
    """One model per view against everything else."""
    seen, x = labelled(), vectors()
    names = sorted(k for k in seen if k in x)
    z = np.array([x[k] for k in names])
    y = np.array([seen[k] for k in names])
    # Known palates are many, so every view gets the same say.
    count = Counter(y)
    weight = np.array([300 / count[v] for v in y])
    models = np.stack([views.train(z, (y == v).astype(float), weight) for v in VIEWS])
    np.save(OUT / "view-models.npy", models)
    return names, y, models


def chances(x, models=None):
    """Chance of each view for each vector. The columns follow VIEWS."""
    models = np.load(OUT / "view-models.npy") if models is None else models
    return np.stack([views.score(m, x) for m in models], 1)


def check(folds=5):
    """How well held-out examples are told apart, with all photographs of a finder together."""
    seen, x = labelled(), vectors()
    who = {file(r): r["catalog"] for r in pool()}
    names = sorted(k for k in seen if k in x and k in who)
    z, y = np.array([x[k] for k in names]), np.array([seen[k] for k in names])
    side = np.array([int(digest("views:" + who[k]), 16) % folds for k in names])
    found = np.zeros((len(names), len(VIEWS)))
    for f in range(folds):
        rest, count = side != f, Counter(y[side != f])
        weight = np.array([300 / count[v] for v in y[rest]])
        for i, v in enumerate(VIEWS):
            found[side == f, i] = views.score(views.train(z[rest], (y[rest] == v) * 1.0, weight), z[side == f])
    guess = np.where(found.max(1) >= 0.5, np.array(VIEWS)[found.argmax(1)], "none")
    table = defaultdict(Counter)
    for a, b in zip(y, guess, strict=True):
        table[a][b] += 1
    return {k: dict(v) for k, v in table.items()}


def sheet(names, paths, stem, notes=None):
    """Numbered thumbnails, a hundred or so per picture."""
    for n in range(0, len(names), COLUMNS * LINES):
        mine = names[n : n + COLUMNS * LINES]
        page = Image.new("RGB", (COLUMNS * SIDE, -(-len(mine) // COLUMNS) * SIDE), "#444")
        pen = ImageDraw.Draw(page)
        for i, k in enumerate(mine):
            with Image.open(paths[k]) as im:
                im = im.convert("RGB")
                im.thumbnail((SIDE - 4, SIDE - 4))
            x, y = i % COLUMNS * SIDE, i // COLUMNS * SIDE
            page.paste(im, (x, y))
            text = str(n + i + 1) + (" " + notes[k] if notes else "")
            pen.rectangle([x, y, x + 7 * len(text) + 4, y + 12], fill="black")
            pen.text((x + 2, y), text, "yellow")
        page.save(f"{stem}-{n // (COLUMNS * LINES)}.jpg", quality=80)


def spread(rows, per):
    """The same number of photographs from every species, in hash order."""
    count, out = Counter(), []
    for r in sorted(rows, key=lambda r: digest("E016:" + r["thumb"])):
        count[r["label"]] += 1
        if count[r["label"]] <= per:
            out.append(r)
    return out


def note(stem, text):
    """Add decisions such as "bbax" to views.csv, one letter per thumbnail of a sample."""
    names = json.loads((OUT / f"{stem}.json").read_text())
    letters = "".join(text.split())
    if len(letters) != len(names):
        raise ValueError(f"{len(letters)} letters for {len(names)} thumbnails")
    old = SEEN.read_text() if SEEN.exists() else "name,view\n"
    SEEN.write_text(old + "".join(f"{k},{LETTER[v]}\n" for k, v in zip(names, letters, strict=True)))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in ("fetch", "embed"):
        part, parts = map(int, sys.argv[2].split("/")) if sys.argv[2:] else (0, 1)
        mine = pool()
        if mode == "fetch":
            todo = [r["thumb"] for r in mine if thumb(r) is None][part::parts]
            print("missing", views.fetch(todo, THUMBS))
        else:
            done = set(vectors())
            paths = [p for r in mine if file(r) not in done and (p := thumb(r))][part::parts]
            encode = views.Glance(WEIGHTS["dinov2-s"], 4, 224)
            views.glance(paths, OUT / f"views-{part}.jsonl", done, encode)
    elif mode == "sample":
        # Thumbnails to label by eye, a few of every species.
        stem, per = sys.argv[2], int(sys.argv[3])
        seen = labelled()
        mine = [r for r in pool() if file(r) not in seen and thumb(r)]
        if sys.argv[4:]:  # only likely or unclear views from above or the side
            x = vectors()
            mine = [r for r in mine if file(r) in x]
            top = chances(np.array([x[file(r)] for r in mine]))[:, 1:].max(1)
            mine = [r for r, c in zip(mine, top, strict=True) if float(sys.argv[4]) <= c <= float(sys.argv[5])]
        mine = spread(mine, per)
        mine.sort(key=lambda r: digest("mix:" + r["thumb"]))
        (OUT / f"{stem}.json").write_text(json.dumps([file(r) for r in mine]))
        sheet([file(r) for r in mine], {file(r): thumb(r) for r in mine}, OUT / stem)
        print(len(mine), "thumbnails")
    elif mode == "learn":
        names, y, _ = learn()
        print(Counter(y), json.dumps(check(), indent=1))
