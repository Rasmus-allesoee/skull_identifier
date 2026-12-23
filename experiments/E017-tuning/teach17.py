"""One table of everything that teaches or measures progress, for the training machine.

teach17.py writes runs/E017/upload/teach/teach.csv. role is teach or check, reviewed says that a person judged the
photograph, trust how much a label counts. Nobody in the unseen test appears, and finders who check never teach.
"""

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from leads17 import OUT, leads
from select17 import AGAIN, CHECKED, NEVER, SURE, VIEWS, chances

from skullbench import look, sets
from skullbench.common import digest, rows, write
from skullbench.sides import fold, genus_fold
from skullid.species import SPECIES

TABLE = OUT / "upload/teach/teach.csv"
LOOKED = Path(__file__).resolve().parent / "looked.csv"
CROPPED = OUT / "museum-crops"  # tables of the crops that cards.py cut out
UNSEEN = OUT / "unseen.json"  # finders and photographs of the locked test, written by freeze17.py
SAME = {"Neovison vison": "Neogale vison", "Mustela vison": "Neogale vison"}
LISTED = {k.split()[0] for k in SPECIES}
KEYS = ("name", "label", "genus", "family", "view", "world", "who", "trust", "role", "reviewed")


def ranks():
    """Genus and family of a species, by its own name or by its genus."""
    known = json.loads((OUT / "taxa.json").read_text())
    genera = json.loads((OUT / "families.json").read_text()) | {g: f for g, f in known.values()}

    def find(label, family=""):
        if label in known:
            return known[label]
        genus = label.split()[0]
        return [genus, genera.get(genus) or family or "unknown"]

    return find


def withheld(label):
    """Genera that never teach, for the unseen test and one tenth of the others for development."""
    genus = label.split()[0]
    return genus in NEVER or (genus not in LISTED and genus_fold(label) == 0)


def trusted(r):
    """How much a community name counts. Research grade and agreement make it firmer."""
    if r["grade"] == "research":
        return 1.0
    return 0.7 if r["agree"] else 0.4


def reviewed(find):
    """Every photograph that a person judged in E006 to E016."""
    bank = rows(OUT / "upload/bank/bank.csv")
    away = {r["who"] for r in bank if r["set"] in AGAIN}
    for r in bank:
        if r["who"] in away:
            continue
        label = SAME.get(r["label"], r["label"])
        world = {"field": "finds", "naturalis": "naturalis"}.get(r["kind"], "museums")
        genus, family = find(label)
        yield dict(
            name=f"{r['set']}/{r['key']}.jpg", label=label, genus=genus, family=family, view=r["view"], world=world,
            who=r["who"], skull=r["skull"], trust=1.0, reviewed=1,
            role="check" if int(r["fold"]) in CHECKED or withheld(label) else "teach",
        )  # fmt: skip


def sorted_finds(find, seen):
    """Photographs that only the sorting model has judged."""
    sure = chances()
    away = json.loads(UNSEEN.read_text())
    people, photos = set(away["people"]), set(away["photos"]) | seen
    people |= {r["catalog"].removeprefix("observer ") for s in AGAIN for r in sets.records_of(s)}
    for r in leads():
        view, chance, _ = sure.get(r["id"], ("", 0, 0))
        checks = fold(dict(kind="field", catalog=f"observer {r['who']}")) in CHECKED and r["who"] in away["earlier"]
        if chance < SURE or r["id"] in photos or r["who"] in people or r["disagree"] or checks:
            continue
        genus, family = find(r["label"])
        if withheld(r["label"]):
            continue
        yield dict(
            name=f"crops/{r['id']}.jpg", label=r["label"], genus=genus, family=family, view=view, world="finds",
            who=digest(r["who"])[:12], trust=round(trusted(r) * min(chance + 0.2, 1), 2), role="teach", reviewed=0,
        )  # fmt: skip


def museum(find, checked):
    """Naturalis skulls from Commons, without those that already sit in a set or had no clear cranium."""
    cut = {r["id"] for p in CROPPED.glob("museum-?.csv") for r in rows(p)}
    cut -= {r["id"] for r in rows(LOOKED.with_name("tagged.csv"))}  # a card or tag is still in the crop
    for r in rows(OUT / "upload/museum/museum.csv"):
        if r["id"] not in cut:
            continue
        genus, family = find(r["label"], r["family"])
        if withheld(r["label"]) or digest("Naturalis:" + r["catalog"])[:12] in checked:
            continue
        yield dict(
            name=f"museum/{r['id']}.jpg", label=r["label"], genus=genus, family=family, view=r["view"], world="naturalis",
            who=digest(r["catalog"])[:12], trust=1.0, role="teach", reviewed=0,
        )  # fmt: skip


if __name__ == "__main__":
    look.refuse(rows(LOOKED), ["old-museums", "old-finds", "finds", "museum"])
    find = ranks()
    old = list(reviewed(find))
    away = json.loads(UNSEEN.read_text())
    out = old + list(sorted_finds(find, set(away["reviewed"]))) + list(museum(find, {r["skull"] for r in old}))
    # A species with a single photograph cannot be learned, only its genus and family.
    count = Counter(r["label"] for r in out if r["role"] == "teach")
    out = [r for r in out if r["role"] == "check" or count[r["label"]] > 1]
    TABLE.parent.mkdir(parents=True, exist_ok=True)
    write(TABLE, [{k: r[k] for k in KEYS} for r in out])
    with (OUT / "upload/finds/finds-picks.csv").open("w") as f:
        place = {r["id"]: r for r in leads()}
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "ext", "host"])
        for r in out:
            i = Path(r["name"]).stem
            if r["world"] == "finds" and not r["reviewed"]:
                w.writerow([i, place[i]["ext"], place[i]["host"]])
    table = defaultdict(Counter)
    for r in out:
        if r["role"] == "teach":
            table[r["label"]][r["world"], r["view"]] += 1
    for k in SPECIES:
        c = table[k]
        print(f"{k:28}", "finds", *(f"{c['finds', v]:5}" for v in VIEWS), " museums", *(f"{c['naturalis', v] + c['museums', v]:4}" for v in VIEWS))
    print(Counter((r["role"], r["world"], r["reviewed"]) for r in out), len(count), "species teach")
