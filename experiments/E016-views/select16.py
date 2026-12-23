"""From scored thumbnails to numbered crop sheets, one skull per finder and species.

select16.py list | second | fetch A/B | crop A/B | sheets. Skulls are taken in hash order among photographs
that probably show a wanted view, so unusual pictures get the same chance as clear ones. Late
uploads by finders nobody has met come first, because only they can become a test. Every
wanted view of a chosen skull comes along, at most one photograph per view.
"""

import glob
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from leads16 import FRESH, LATE, NAMES, OUT, TAXA, known
from PIL import Image, ImageDraw, ImageOps
from views16 import VIEWS, chances, file, labelled, pool, vectors

from skullaudit import views
from skullbench.common import digest
from skullid.crop import Masker, propose

FULL = Path("data/previews/e016-full")
SHEETS = OUT / "sheets"
LIST = OUT / "list.json"
SECOND = OUT / "list-2.json"  # palates of species whose first list gave too few unseen ones
SHORT = ("Vulpes vulpes", "Canis familiaris", "Felis catus", "Capreolus capreolus", "Sus scrofa")
SHORT += ("Ovis aries", "Oryctolagus cuniculus", "Ondatra zibethicus", "Meles meles")
LEAST = 0.4  # chance of a view below which a photograph is not looked at
TESTS = 18  # skulls per species and view shown as possible tests
LENDERS = 40  # skulls per species and view shown as possible references
ENOUGH = 60  # older palates that make further ones unnecessary
OTHERS, STRANGERS = 6, 9  # skulls per species off the list, met before and never met
COLUMNS, LINES, SIDE = 12, 8, 160


def skulls():
    """{(label, record): {view: photograph}} for every record with a likely view."""
    x, seen = vectors(), labelled()
    rows = [r for r in pool() if file(r) in x]
    chance = chances(np.array([x[file(r)] for r in rows]))
    found = defaultdict(dict)
    for r, c in zip(rows, chance, strict=True):
        view, share = VIEWS[int(c.argmax())], float(c.max())
        said = seen.get(file(r))
        if said in VIEWS:  # a person has looked already
            view, share = said, 1.0
        if share < LEAST or said in ("none", "front"):
            continue
        old = found[r["label"], r["record"]].get(view)
        if old is None or old["chance"] < share:
            found[r["label"], r["record"]][view] = dict(r, view=view, chance=round(share, 3))
    return found


def one_each(found, people):
    """One skull per finder and species. A known skull stays, then late and richer ones win."""
    best = {}
    for (label, record), mine in found.items():
        r = next(iter(mine.values()))
        fresh = r["catalog"] not in people and r["created"] >= LATE
        rank = (r["known"], fresh, len(mine), digest("E016:" + record))
        key = label, r["catalog"]
        if key not in best or best[key][0] < rank:
            best[key] = rank, fresh, mine
    out = defaultdict(list)
    for (label, _), (rank, fresh, mine) in best.items():
        out[label].append((rank[-1], fresh, rank[0], mine))
    return {k: sorted(v, key=lambda s: s[0]) for k, v in out.items()}


def quota(rows, goals):
    """Skulls in hash order until every view has enough photographs."""
    count, out = Counter(), []
    for mine in rows:
        if any(count[v] < goals[v] for v in mine):
            count.update(list(mine))
            out.append(mine)
    return out


def chosen():
    records, people = known()
    palates = Counter(k for (k, _), s in records.items())
    for label, mine in sorted(one_each(skulls(), people).items()):
        fresh = [m for _, f, k, m in mine if f and not k]
        rest = [m for _, f, k, m in mine if not f or k]
        if label in TAXA or label in NAMES:
            tests = quota(fresh, dict.fromkeys(VIEWS, TESTS))
            spare = [m for m in fresh if m not in tests]
            goals = dict.fromkeys(VIEWS, LENDERS)
            if palates[label] >= ENOUGH:
                goals["below"] = 0
            lenders = quota(rest + spare, goals)
        elif label in FRESH:
            tests, lenders = fresh[:STRANGERS], []
        else:
            tests, lenders = fresh[: OTHERS // 2], (rest + fresh[OTHERS // 2 :])[: OTHERS // 2]
        for role, some in (("test", tests), ("lend", lenders)):
            for m in some:
                for v in VIEWS:
                    # The palate of a known skull already sits in an earlier set.
                    if v in m and not (v == "below" and m[v]["known"]):
                        yield dict(m[v], role=role)


def second():
    """New finders of the short species with a likely palate, and all views of those skulls."""
    done = {(r["label"], r["record"]) for r in json.loads(LIST.read_text())}
    for label, mine in sorted(one_each(skulls(), known()[1]).items()):
        for _, fresh, again, m in mine if label in SHORT else ():
            if fresh and not again and "below" in m and (label, m["below"]["record"]) not in done:
                for v in VIEWS:
                    if v in m:
                        yield dict(m[v], role="test")


def path(r):
    return FULL / views.name(r["url"])


def full(r):
    with Image.open(path(r)) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def boxes():
    found = {}
    for name in glob.glob(str(OUT / "boxes-*.json")):
        found |= json.loads(Path(name).read_text())
    return found


def crop(rows, part):
    """Suggested boxes, saved every fifty photographs so an interrupted run resumes."""
    store = OUT / f"boxes-{part}.json"
    mine, done = json.loads(store.read_text()) if store.exists() else {}, boxes()
    masker = Masker()
    for i, r in enumerate(rows):
        if r["url"] not in done and path(r).exists():
            try:
                mine[r["url"]] = propose(full(r), masker)
            except OSError:
                continue
        if i % 50 == 49:
            store.write_text(json.dumps(mine))
    store.write_text(json.dumps(mine))


def pages(rows):
    """Species and views stay together, tests before lenders. Yields page number and rows."""
    order = lambda r: (r["role"] != "test", r["label"], VIEWS.index(r["view"]), digest(r["url"]))  # noqa: E731
    rows = sorted(rows, key=order)
    size = COLUMNS * LINES
    for n in range(0, len(rows), size):
        yield n // size, rows[n : n + size]


def shown():
    """All sheets. The second list starts at page 100."""
    for start, path in ((0, LIST), (100, SECOND)):
        for n, mine in pages(json.loads(path.read_text())) if path.exists() else ():
            yield start + n, mine


INK = dict(below="yellow", above="cyan", side="lime")


def draw(number, rows, found):
    sheet = Image.new("RGB", (COLUMNS * SIDE, LINES * SIDE), "#444")
    pen, last = ImageDraw.Draw(sheet), None
    for i, r in enumerate(rows):
        x, y = i % COLUMNS * SIDE, i // COLUMNS * SIDE
        if r["url"] in found:
            im = full(r).crop(found[r["url"]])
            im.thumbnail((SIDE - 4, SIDE - 4))
            sheet.paste(im, (x, y))
        text, group = f"{i + 1}", (r["label"], r["view"])
        if group != last:
            text += f" {r['label'].split()[0][:9]} {r['label'].split()[1][:5]} {r['view']}"
        last = group
        pen.rectangle([x, y, x + 6 * len(text) + 4, y + 12], fill="black")
        pen.text((x + 2, y), text, INK[r["view"]])
    sheet.save(SHEETS / f"{number:03}.jpg", quality=82)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "list":
        rows = list(chosen())
        LIST.write_text(json.dumps(rows))
        table = defaultdict(Counter)
        for r in rows:
            table[r["label"]][r["role"], r["view"]] += 1
        for k, c in table.items():
            print(f"{k:26}", *(f"{c[a, v]:4}" for a in ("test", "lend") for v in VIEWS))
        print(len(rows), "photographs", Counter((r["role"], r["view"]) for r in rows))
        sys.exit()
    if mode == "second":
        rows = list(second())
        SECOND.write_text(json.dumps(rows))
        print(len(rows), "photographs", Counter((r["label"], r["view"]) for r in rows))
        sys.exit()
    rows = [r for _, mine in shown() for r in mine]
    if mode == "sheets":
        # Only pages whose crops are all there, so review can start before cropping ends.
        SHEETS.mkdir(exist_ok=True)
        found, ready = boxes(), []
        for n, mine in shown():
            if all(r["url"] in found or not path(r).exists() for r in mine):
                ready.append(n)
                if not (SHEETS / f"{n:03}.jpg").exists():
                    draw(n, mine, found)
        print("ready", ready, "of", n + 1, "sheets", sum(r["url"] in found for r in rows), "crops")
        sys.exit()
    part, parts = map(int, sys.argv[2].split("/"))
    if mode == "fetch":
        print("missing", views.fetch([r["url"] for r in rows][part::parts], FULL, most=200))
    else:
        start = time.time()
        crop(rows[part::parts], part)
        print(len(boxes()), "boxes", round(time.time() - start), "s")
