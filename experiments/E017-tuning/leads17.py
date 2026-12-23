"""Every mammal bone record on iNaturalist, as metadata only, and the photographs worth a look.

leads17.py fetch BAND reads one band of record numbers and is resumed from its cached pages.
leads17.py list writes runs/E017/leads.jsonl, one row per photograph, and the photographs whose
thumbnails are still missing as runs/E017/upload/leads/photos.csv.
"""

import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from skullaudit.finds import BONE, MAMMALS, in_europe, sweep
from skullbench.common import digest
from skullbench.photos import split
from skullid.species import SPECIES

ROOT = Path("data/raw/e017/inat")
OUT = Path("runs/E017")
LEADS = OUT / "leads.jsonl"
# Record numbers grow with time. The bands hold roughly a third of the records each.
EDGES = (0, 135_000_000, 255_000_000, 1_000_000_000)
FIELDS = (
    "(id:!t,created_at:!t,observed_on:!t,location:!t,quality_grade:!t,place_ids:!t,user:(id:!t),"
    "num_identification_agreements:!t,num_identification_disagreements:!t,"
    "taxon:(id:!t,name:!t,rank:!t,ancestor_ids:!t),photos:(url:!t,license_code:!t))"
)
QUERY = dict(taxon_id=MAMMALS, fields=FIELDS) | BONE
EXTRA = ("Dama dama", "Capra hircus")  # possible names that E016 left out
FEWER = 600  # records of a species off the list
PHOTOS = 6  # photographs per record
RANKS = ("species", "subspecies", "hybrid", "form", "variety")


def records(fetch=False, bands=(0, 1, 2)):
    for b in bands:
        yield from sweep(ROOT, f"bones-{b}", QUERY, EDGES[b], EDGES[b + 1], fetch)


def species(r):
    """The species name, also for a subspecies. None when the record names nothing that narrow."""
    words = r["taxon"]["name"].replace("×", "").split()
    return " ".join(words[:2]) if r["taxon"]["rank"] in RANKS and len(words) > 1 else None


def row(r, i, p):
    number, ext, host = split(p["url"])
    where = [round(float(v), 3) for v in (r.get("location") or "").split(",") if v]
    return dict(
        id=number, ext=ext, host=host, record=str(r["id"]), photo=i, label=species(r),
        lineage=r["taxon"].get("ancestor_ids") or [], who=str(r["user"]["id"]), created=r["created_at"][:10],
        grade=r["quality_grade"], agree=r["num_identification_agreements"],
        disagree=r["num_identification_disagreements"], europe=in_europe(r), where=where,
        rights=p["license_code"] or "all rights reserved",
    )  # fmt: skip


def kept(found):
    """All records of the listed species and a share, in hash order, of every other one."""
    groups = defaultdict(list)
    for r in found:
        if species(r) and r["photos"]:
            groups[species(r)].append(r)
    for label, mine in groups.items():
        most = None if label in SPECIES or label in EXTRA else FEWER
        yield from sorted(mine, key=lambda r: digest(f"E017:{r['id']}"))[:most]


def leads():
    return [json.loads(x) for x in LEADS.open()]


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        print(sys.argv[2], sum(1 for _ in records(True, [int(sys.argv[2])])), "records")
    else:
        found = {r["id"]: r for r in records()}
        rows = [row(r, i, p) for r in kept(found.values()) for i, p in enumerate(r["photos"][:PHOTOS])]
        rows = list({r["id"]: r for r in rows}.values())
        with LEADS.open("w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        # The first list held the photographs that E016 had looked at.
        pool = {split(r["url"])[0] for r in json.loads(Path("runs/E016/pool.json").read_text())}
        todo = [r for r in rows if r["id"] not in pool]
        with (OUT / "upload/leads/photos.csv").open("w") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["id", "ext", "host"])
            out.writerows([r["id"], r["ext"], r["host"]] for r in todo)
        count = Counter(r["label"] for r in {r["record"]: r for r in rows}.values())
        late = Counter(r["label"] for r in {r["record"]: r for r in rows if r["created"] >= "2024-05-01"}.values())
        print(len(found), "records", len(rows), "photographs", len(count), "species", len(todo), "new")
        print({k: (count[k], late[k]) for k in (*SPECIES, *EXTRA)})
