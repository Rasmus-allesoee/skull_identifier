"""Which finders are tested, which photographs a person looks at, and which may teach.

select17.py draws the candidates for the unseen test in hash order. review17.py lays them out by eye.
A finder who may be tested is new, uploaded after 1 May 2024 and shows a listed species from a
wanted side. Species come one after the other from the scarcest on, so a finder with several goes to the scarcest.
"""

import csv
import io
import json
from collections import Counter, defaultdict

from leads17 import EXTRA, OUT, leads
from PIL import Image, ImageDraw

from skullbench import sets
from skullbench.common import digest
from skullbench.photos import split
from skullid.species import SPECIES

LATE = "2024-05-02"  # both encoders learned from the archive of 1 May 2024
VIEWS = ("below", "above", "side")
LOOK = 18  # candidates per species and view, of which twelve should pass
SURE = 0.5  # chance of a view above which a photograph counts as that view
CHECKED = (0, 1, 2)  # folds of earlier finders that only measure progress
# Genera that no set has held and that never teach, close relatives of listed names among them.
NEVER = """Alouatta Atelerix Axis Bubalus Capricornis Cavia Cerdocyon Coendou Conepatus Crocuta Ctenomys Dasyprocta
Delphinapterus Eptesicus Galictis Gazella Geomys Giraffa Hydropotes Leopardus Lycalopex Macaca Melogale Mirounga
Oreamnos Oryx Osphranter Pagophilus Panthera Pekania Perameles Pseudois Spilogale Tapirus Urocitellus""".split()
FEWER = 5  # candidates per never taught genus and view, and per taught species off the list and view
KNOWN, OTHERS = 1, 160  # per taught species off the list, and photographs of them in all
AGAIN = ("views-confirmation-v1", "views-strangers-v1")  # the test of E016, set aside once more
COLUMNS, LINES, SIDE = 12, 8, 160


def chances():
    """{photograph: (view, chance)} from the sorting model."""
    found = {}
    for path in sorted((OUT / "views").glob("chances*.csv")):
        for r in csv.DictReader(path.open()):
            view = max(VIEWS, key=lambda v: float(r[v]))
            found[r["id"]] = view, float(r[view]), 1 - float(r["none"])
    return found


def earlier():
    """Finders of every set so far, and the photographs in them."""
    people, photos = set(), set()
    for lock in sorted(sets.LOCKS.glob("*.sha256")):
        if (sets.ROOT / lock.stem / "records.json").exists():
            for r in sets.records_of(lock.stem):
                if str(r.get("catalog", "")).startswith("observer "):
                    people.add(r["catalog"].removeprefix("observer "))
                    photos.add(split(r["url"])[0])
    return people, photos


def sheet(items, path, picture):
    """Numbered crops, a hundred or so per page."""
    page = Image.new("RGB", (COLUMNS * SIDE, -(-len(items) // COLUMNS) * SIDE), "#444")
    pen = ImageDraw.Draw(page)
    for i, r in enumerate(items):
        with Image.open(io.BytesIO(picture(r))) as im:
            im = im.convert("RGB")
            im.thumbnail((SIDE - 4, SIDE - 4))
        x, y = i % COLUMNS * SIDE, i // COLUMNS * SIDE
        page.paste(im, (x, y))
        text = f"{i + 1} {r['view'][0]}"
        pen.rectangle([x, y, x + 7 * len(text) + 4, y + 12], fill="black")
        pen.text((x + 2, y), text, "yellow")
    page.save(path, quality=82)


def candidates():
    """Photographs for review, {(label, view): rows}, at most one per record and view, each finder for one label."""
    sure, (people, _) = chances(), earlier()
    groups, crowd = defaultdict(lambda: defaultdict(list)), defaultdict(set)
    for r in leads():
        view, chance, _ = sure.get(r["id"], ("", 0, 0))
        if chance >= SURE:
            crowd[r["label"], view].add(r["who"])
        if r["created"] < LATE or r["who"] in people or r["disagree"]:
            continue
        view, chance, _ = sure.get(r["id"], ("", 0, 0))
        if chance >= SURE:
            groups[r["label"]][view].append(dict(r, view=view, chance=chance))
    wanted = [*SPECIES, *EXTRA]
    never = [k for k in groups if k.split()[0] in NEVER]
    others = [k for k in groups if k not in wanted and k not in never]
    size = {k: sum(map(len, v.values())) for k, v in groups.items()}
    taken, out = {}, {}
    for some, most in ((sorted(wanted, key=lambda k: size.get(k, 0)), LOOK), (never, FEWER), (others, KNOWN)):
        for label in some:
            for view in sorted(VIEWS, key=lambda v: len(groups[label][v])):
                mine, seen = [], set()
                room = min(most, max(len(crowd[label, view]) // 2, 2))  # half of the finders stay to teach
                pool = sorted(groups[label][view], key=lambda r: digest(f"E017:{r['record']}:{r['id']}"))
                # A finder already drawn for this label comes first, since two sides of one skull are worth more.
                pool.sort(key=lambda r: taken.get(r["who"], ("",))[0] != label)
                for r in pool:
                    if len(mine) == room:
                        break
                    if r["who"] in seen or taken.get(r["who"], (label, r["record"])) != (label, r["record"]):
                        continue
                    taken[r["who"]] = label, r["record"]
                    seen.add(r["who"])
                    mine.append(r)
                if mine:
                    out[label, view] = mine
    rest = sorted((k for k in out if k[0] in others), key=lambda k: digest("E017:" + "|".join(k)))
    for k in rest[OTHERS:]:
        del out[k]
    return out


if __name__ == "__main__":
    found = candidates()
    count = Counter()
    for (label, view), mine in found.items():
        count[label, view] = len(mine)
    for label in (*SPECIES, *EXTRA):
        print(f"{label:28}", *(f"{v} {count[label, v]:3}" for v in VIEWS))
    rest = [k for k in found if k[0] not in SPECIES and k[0] not in EXTRA]
    print("never", sum(count[k] for k in rest if k[0].split()[0] in NEVER), "others",
          sum(count[k] for k in rest if k[0].split()[0] not in NEVER))  # fmt: skip
    rows = [r for mine in found.values() for r in mine]
    print(len(rows), "photographs", len({r["who"] for r in rows}), "finders")
    (OUT / "candidates.json").write_text(json.dumps(rows))
