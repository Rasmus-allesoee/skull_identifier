"""Every photograph that may show a skull from any side, for the list, five new names and strangers.

leads16.py fetch A/B reads metadata pages. leads16.py pool writes runs/E016/pool.json, one row per
photograph, with the part each observation can play. Records of earlier sets come back for
their other photographs. E015's thumbnails are reused.
"""

import json
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

E015 = Path(__file__).resolve().parent.parent / "E015-depth"
sys.path.insert(0, str(E015))
from leads15 import DEEP, LATE, ROUTES, SCARCE, TAXA, TEACH, UNTAUGHT, leads, name  # noqa: E402

from skullaudit.finds import BONE, in_europe, label_of, photos, search  # noqa: E402
from skullbench import sets  # noqa: E402
from skullbench.common import digest  # noqa: E402

ROOT = Path("data/raw/e016/inat")
OUT = Path("runs/E016")
POOL = OUT / "pool.json"
NAMES = {
    "Alces alces": 522193,
    "Bos taurus": 74113,
    "Capra hircus": 123070,
    "Equus caballus": 209233,
    "Dama dama": 42161,
}
# Genera that never taught or tested anything, for one more test with the truly unknown.
FRESH = """Syncerus caffer|Ovibos moschatus|Otaria flavescens|Hippopotamus amphibius|Cynomys ludovicianus
Tursiops truncatus|Notamacropus rufogriseus|Scalopus aquaticus|Sigmodon hispidus|Tragelaphus strepsiceros
Eumetopias jubatus|Connochaetes taurinus|Neotoma fuscipes|Globicephala melas|Thomomys talpoides
Bassariscus astutus|Camelus dromedarius|Odobenus rosmarus|Thylogale billardierii|Cuniculus paca
Antidorcas marsupialis|Scapanus latimanus|Chaetophractus villosus|Ammotragus lervia|Pseudocheirus peregrinus
Blarina brevicauda|Tamias striatus|Rusa unicolor|Clethrionomys glareolus|Crocidura russula
Apodemus sylvaticus|Cricetus cricetus|Aepyceros melampus|Pontoporia blainvillei|Sorex araneus"""
FRESH = tuple(FRESH.replace("\n", "|").split("|"))
CAP = 500  # observations per new name
OTHERS = 50  # observations per species off the list
PHOTOS = 6  # photographs per observation for scarce and known skulls
FEWER = 4  # for everything else
SCARCE += ("Sciurus vulgaris", "Erinaceus europaeus", "Pipistrellus pipistrellus", "Plecotus auritus")
SETS = (
    "independent-palatal-v1",
    "confirm-fox-squirrel-v1",
    "fresh-palatal-v1",
    "north-references-v1",
    "north-confirmation-v1",
    "strangers-tuning-v1",
    "strangers-confirmation-v1",
    "deep-references-v1",
    "deep-confirmation-v1",
    "outside-references-v1",
    "outside-confirmation-v1",
)


def fresh():
    """Taxon numbers of the new strangers."""
    ids = {}
    for area in ("world", "europe"):
        found = json.loads(Path(f"data/raw/e015/species-{area}.json").read_text())["results"]
        ids |= {r["taxon"]["name"]: r["taxon"]["id"] for r in found}
    return {k: ids[k] for k in FRESH}


def jobs():
    for label, taxon in NAMES.items():
        for route, query in ROUTES.items():
            yield name(label, route), query | dict(taxon_id=taxon), DEEP if route != "text" else 3
    for label, taxon in fresh().items():
        yield name(label, "bone"), BONE | dict(taxon_id=taxon), 1


def new_leads():
    taxa = NAMES | fresh()
    found = {k: {} for k in taxa}
    for job in jobs():
        for r in search(ROOT, *job)[0]:
            label = label_of(r, taxa)
            if label and r["photos"]:
                found[label].setdefault(str(r["id"]), r)
    return found


def known():
    """{(label, last six digits of the record): set} and every observer already met."""
    records, people = {}, set()
    for s in SETS:
        for r in sets.records_of(s):
            if str(r.get("catalog", "")).startswith("observer "):
                records[r["label"], str(r["record"])[-6:]] = s
                people.add(r["catalog"])
    return records, people


def ordered(pool):
    return sorted(
        pool, key=lambda r: (r["created_at"] < LATE, not in_europe(r), digest(f"E015:{r['id']}"))
    )


def pool():
    """Known skulls first, then new observations in the order E015 used."""
    records, _ = known()
    listed = leads(("bones", "words"))
    scan = json.loads((E015.parent.parent / "runs/E015/scan-photos.json").read_text())
    marked = {(r["label"], r["record"]) for r in scan}
    for label, mine in leads(("scan",)).items():
        listed[label] |= {k: r for k, r in mine.items() if (label, k) in marked}
    others = leads(("outside",))
    fresh_leads = new_leads()
    for label in NAMES:
        fresh_leads[label] |= {
            k: r for k, r in others.pop(label).items() if k not in fresh_leads[label]
        }
    for group, cap in ((listed, 600), (fresh_leads, None), (others, OTHERS)):
        for label, mine in group.items():
            most = cap or (CAP if label in NAMES else OTHERS)
            old = [r for k, r in mine.items() if (label, k[-6:]) in records]
            new = [r for k, r in mine.items() if (label, k[-6:]) not in records]
            for r in old + ordered(new)[:most]:
                again = (label, str(r["id"])[-6:]) in records
                wide = again or label in SCARCE or label in NAMES
                for p in photos(r, label, PHOTOS if wide else FEWER):
                    yield dict(p, known=again)


def thumbs():
    """Where a thumbnail may already lie."""
    return [Path(f"data/previews/{e}-thumbs") for e in ("e016", "e015", "e014", "e013")]


FOLDERS = thumbs()


def thumb(r):
    file = digest(r["thumb"])
    return next((f / file for f in FOLDERS if (f / file).exists()), None)


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        part, parts = map(int, sys.argv[2].split("/")) if sys.argv[2:] else (0, 1)
        with ThreadPoolExecutor(2) as workers:
            work = lambda job: (job[0], *search(ROOT, *job, fetch=True))  # noqa: E731
            for cached, rows, total in workers.map(work, list(jobs())[part::parts]):
                print(cached, len(rows), "of", total, flush=True)
    else:
        rows = list({(r["label"], r["thumb"]): r for r in pool()}.values())
        OUT.mkdir(exist_ok=True)
        POOL.write_text(json.dumps(rows))
        count, have = Counter(), Counter()
        for r in rows:
            count[r["label"]] += 1
            have[r["label"]] += thumb(r) is not None
        for k in count:
            mine = [r for r in rows if r["label"] == k]
            kind = "list" if k in TAXA else "name" if k in NAMES else "off"
            if k in TEACH + UNTAUGHT and k not in NAMES:
                kind = "off, met"
            print(
                f"{k:26}{kind:9}", count[k], "photographs", len({r["record"] for r in mine}), "records",
                len({r["record"] for r in mine if r["known"]}), "known", count[k] - have[k], "to fetch",
            )
        print(len(rows), sum(count.values()) - sum(have.values()), "to fetch")
