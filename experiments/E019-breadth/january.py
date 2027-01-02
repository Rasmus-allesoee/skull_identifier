"""One table of every photograph that may teach the encoders of January, and of those that measure progress.

E018's table, the finds it left out, the new raccoons and deer and every spent test. Nobody from world-finds-v2 teaches, with any photograph.
Rows with the role spare belong to people whose finds measure progress, and those with the role clue to the test part of AnimalClue, the only published test on bones that
the public found. Both teach only in the final run. Rows with the role plenty never teach. Every teacher needs an outline, or a raccoon would be known by never lying on a
strange ground, and seven thousand of them would cost hours of graphics time that the names of the north and the thin ones need more.
Run with PYTHONPATH=src .venv/bin/python experiments/E019-breadth/january.py
january.py final writes the table of the last training to upload/final. Until 2 January the older sets held their finders under a second code, so 152 people of
world-finds-v2 taught with older photographs, and the left-out finds held 13 records of unseen-names. The table of January stays as the encoders of January read it, and this one leaves both out.
january.py rival makes the list of teachers that the pair of E018 has never described, so that both sides of the comparison learn from the same skulls.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from skullbench import sets
from skullbench.common import digest
from skullid.species import SPECIES

OUT = Path("runs/E019/upload/january")
FIELDS = ["name", "label", "genus", "family", "view", "world", "who", "trust", "role", "reviewed", "record"]
SAME = {"Mustela richardsonii": "Mustela erminea", "Mustela frenata": "Neogale frenata"}  # stoats of America teach as E018 had them
SAME |= {r["name"]: r["species"] for r in csv.DictReader(open("src/skullid/world.csv")) if r["name"] != r["species"]}  # two spellings are one animal
CLUE = OUT / "animalclue.json"  # iNaturalist's record numbers of the published test, from the open list of its files


def table(path):
    return list(csv.DictReader(open(path)))


def ranks():
    """Genus and family of a name, from E018's table and GBIF. A name that both lack takes the family of its genus."""
    out = {SAME.get(r["label"], r["label"]): r["family"].capitalize() for r in table("runs/E018/upload/full/full.csv")}
    for k, r in json.loads(Path("runs/E019/place/names.json").read_text()).items():
        if r.get("family"):
            out.setdefault(SAME.get(k, k), r["family"])
    genera = {k.split()[0]: v for k, v in out.items()}
    return lambda k: (k.split()[0], out.get(k) or genera.get(k.split()[0]))


def others(known):
    """Every other name that museum skulls and 3D scans bring, as (families, twins) for kaggle/learn.py. A twin is what a source calls an animal that the tool calls otherwise.

    Fossils and names that no database knows have an empty twin, and their pictures do not teach.
    """
    twins, families = dict(SAME), {}
    for f in ("museum-names", "scan-names"):
        for r in table(f"results/E019/{f}.csv"):
            label = SAME.get(r["label"], r["label"])
            if label:
                families[label] = r["family"]
            if r["given"] != label:
                twins[r["given"]] = label
    for f, k in (("types/skulls.csv", "label"), ("museums/museums.csv", "label"), ("scans/fetched.csv", "species")):
        for r in table(f"runs/E019/upload/{f}"):
            label = twins.get(r[k], r[k])
            if label:
                families.setdefault(label, None)
    return {k: known(k)[1] or v for k, v in families.items()}, twins


def write(path, fields, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerows([fields, *rows])


def spent():
    """Photographs of finished tests that lie in no table yet, under the names they have in the archives on Kaggle."""
    for name in ("scarce-collections-v1", "scarce-finds-v1", "scarce-strangers-v1"):
        for r in sets.records_of(name):
            world = "museums" if r["kind"] == "museum" else "finds"
            if name == "scarce-strangers-v1" and r["source"] != "iNaturalist":
                world = "museums" if "ollection" in r["source"] or "useum" in r["source"] else "finds"
            yield dict(
                name=f"fresh/{digest(r['id'])[:16]}.jpg",
                label=r["label"],
                view=r["view"],
                world=world,
                who=r["finder"],
                trust="1.0",
                record=r["record"],
                reviewed="1",
            )


def recorded():
    """iNaturalist's record number of a row, or nothing. Older sets hold GBIF's number instead, so the photograph decides."""
    of = {}
    for line in open("runs/E017/leads.jsonl"):
        r = json.loads(line)
        of[str(r["id"])] = str(r["record"])
    held = {}
    for path in Path("runs/bank").glob("*/records.json"):
        for r in json.loads(path.read_text()):
            photo = re.search(r"/photos/(\d+)", r.get("url") or "")
            if photo:
                held[f"{path.parent.name}/{r['key']}"] = of.get(photo[1])

    def record(r):
        stem = r["name"].rsplit(".", 1)[0]
        return of.get(stem.split("/")[1]) if stem.startswith("crops/") else held.get(stem)

    return record


def unseen():
    """Record numbers of the locked finds of new names, and the person and genus of each. A second record of the same person and genus may show the same skull."""
    from more import finders

    about = {r["catalogNumber"]: r for r in map(json.loads, open("runs/E019/place/bones.jsonl"))}
    found, codes = [r for p in sorted(Path("runs/E019/upload/unseen").glob("*.csv")) for r in table(p)], finders()
    people = lambda r: codes.get(about[r["record"]]["rightsHolder"]) or {digest("name " + str(about[r["record"]]["rightsHolder"]))[:12]}  # noqa: E731
    return {r["record"] for r in found}, {(w, r["label"].split()[0]) for r in found for w in people(r)}


def main(final=False):
    to = OUT.with_name("final") if final else OUT
    v2 = sets.records_of("world-finds-v2")
    never = {r["finder"] for r in v2}
    away = json.loads(Path("runs/E019/upload/away/away.json").read_text())
    assert never <= set(away["locked"]), "The list of people who may never teach is old"
    measured, known = set(away["check"]), ranks()
    clue, record = set(json.loads(CLUE.read_text())), recorded()
    same = sets.codes() if final else {}
    new, pairs = unseen() if final else (set(), set())
    rows, count = {}, Counter()

    def add(r, source, role=None):
        label = SAME.get(r["label"], r["label"])
        role, r = role or r["role"], r | dict(who=same.get(r["who"], r["who"]))
        if r["who"] in never:
            count["never", source] += 1
            return
        number = record(r) or r.get("record", "")
        if number in new or (r["who"], label.split()[0]) in pairs:
            count["a locked new name", source] += 1
            return
        if role == "teach" and record(r) in clue:
            role = "clue"
        if role == "teach" and r["who"] in measured and source != "full":
            role = "spare"
        if r["name"] in rows:
            count["twice", source] += 1
            return
        genus, family = known(label)
        if not family:
            count["no family", label] += 1
            return
        rows[r["name"]] = {k: r.get(k, "") for k in FIELDS} | dict(
            label=label, genus=genus, family=family, role=role, reviewed=r.get("reviewed", "0"), source=source, record=number
        )
        count[role, source] += 1

    for r in table("runs/E018/upload/full/full.csv"):
        add(r, "full")
    for r in spent():
        add(r, "spent", "teach")
    for r in table("runs/E019/upload/more/more.csv"):
        add(r, "left out", "teach")
    for r in table("runs/E019/upload/new/new.csv"):
        add(r, "new", "teach")
    out = list(rows.values())
    families, twins = others(known)
    out = [r for r in out if twins.get(r["label"]) != ""]
    families |= {r["label"]: r["family"] for r in out}
    genera = {}  # one genus lies in one family, whatever its sources say
    for k, v in families.items():
        genera.setdefault(k.split()[0], Counter())[v] += 1
    families = {k: genera[k.split()[0]].most_common(1)[0][0] for k in families}
    for r in out:
        r["family"] = families[r["label"]]
    lost = sorted(k for k, v in families.items() if not v)
    assert not lost, f"No family for {lost}"
    plenty(out)
    # A name with a single photograph has nothing to be compared with, but it may gain skulls from museums later
    if final:
        sets.apart(out, v2, same)
    to.mkdir(parents=True, exist_ok=True)
    with open(to / "january.csv", "w", newline="") as f:
        w = csv.DictWriter(f, [*FIELDS, "source"], lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    write(to / "families.csv", ("label", "family"), sorted(families.items()))
    write(to / "twins.csv", ("name", "label"), sorted(twins.items()))
    print(len(families), "names with a family,", len(twins), "twins")
    for k, n in sorted(count.items(), key=str):
        print(n, *k)
    teach = [r for r in out if r["role"] == "teach"]
    finds = Counter(r["label"] for r in teach if r["world"] == "finds")
    print(len(teach), "teach,", len({r["label"] for r in teach}), "names,", sum(n >= 30 for n in finds.values()), "with 30 finds,", len(finds), "with any,",
          "northern", sum(finds[k] for k in SPECIES), finds.most_common(8))  # fmt: skip


def plenty(rows, most=500):
    """Mark the finds of a name outside the north beyond most. Those with an outline stay first, then one of every finder, then their second ones."""
    drawn = {r["name"] for p in Path("runs/E018/outlines").rglob("outline-[0-9]*.csv") for r in table(p)}
    turn, count, places = Counter(), Counter(), []
    for i in np.random.default_rng(43).permutation(len(rows)):
        r = rows[i]
        if r["world"] == "finds" and r["role"] in ("teach", "spare") and r["label"] not in SPECIES:
            turn[r["label"], r["who"]] += 1
            places.append((r["role"] == "spare", r["name"] not in drawn, turn[r["label"], r["who"]], int(i)))
    for *_, i in sorted(places):
        count[rows[i]["label"]] += 1
        if count[rows[i]["label"]] > most and rows[i]["name"] not in drawn:
            rows[i]["role"] = "plenty"
    used = [r for r in rows if r["role"] == "teach"]
    print(sum(r["role"] == "plenty" for r in rows), "rows of plentiful names stay out,", sum(r["name"] not in drawn for r in used), "of", len(used), "teachers lack an outline")


def rival(enough=100):
    """Museum skulls, and finds of names that have fewer than enough in what the pair has read. More photographs of a raccoon would not change its naming step."""
    e018 = json.loads(Path("runs/E018/colour/names.json").read_text())
    known = set(e018["names"]) | set(json.loads(Path("runs/E019/more-finds/all/names.json").read_text()))
    before = {r["label"] for r in e018["rows"]}
    old = {r["label"]: r["name"] for r in table(OUT / "twins.csv") if r["name"] in before and r["label"] not in before}
    rows = [r for r in table(OUT / "january.csv") if r["role"] == "teach"]
    count = Counter(r["label"] for r in rows if r["world"] == "finds" and r["name"] in known)
    rows = [r | dict(label=old.get(r["label"], r["label"])) for r in rows if r["name"] not in known and (r["world"] != "finds" or count[r["label"]] < enough)]
    with open(OUT / "rival.csv", "w", newline="") as f:
        w = csv.DictWriter(f, [*FIELDS, "source"], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "photographs of", len({r["label"] for r in rows}), "names,", Counter(r["world"] for r in rows))


if __name__ == "__main__":
    rival() if sys.argv[1:] == ["rival"] else main("final" in sys.argv[1:])
