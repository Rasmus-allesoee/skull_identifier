"""Naturalis skulls photographed from below and from the side, for training, as Wikimedia Commons has them.

museum17.py fetch SERIES caches the listing of ZMA or RMNH numbers. museum17.py list writes
runs/E017/upload/museum/museum.csv with one row per photograph. Names come from the archive that Naturalis publishes. Listed
species give every skull, others only a few, so that no museum style drowns the finds. Two animals under one
number, uncertain names and people are left out.
"""

import csv
import io
import re
import sys
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from skullaudit.commons import listing, parts
from skullbench.common import digest, write
from skullid.species import SPECIES

OUT = Path("runs/E017/upload/museum")
VIEWS = dict(pal="below", ven="below", dor="above", lat="side")
SAME = {"Neovison vison": "Neogale vison", "Mustela vison": "Neogale vison"}
MOST, FEWER = 400, 12  # skulls of a listed species and of any other
CACHE = Path("data/raw/e017/commons")
SERIES = dict(zma="ZMA.MAM", rmnh="RMNH.MAM")
NAME = re.compile("[A-Z][a-z]+ [a-z]+(?:-[a-z]+)?")


def photographs():
    """{catalogue number: {view: address}} on Commons. The first file of a side is used."""
    found = defaultdict(dict)
    for stem, start in SERIES.items():
        for title, url in listing(CACHE, stem, f"Naturalis Biodiversity Center - {start}"):
            p = parts(title)
            view = p and VIEWS.get(p["view"].lower())
            if view and re.search("skull|skeleton", p["part"], re.I):
                found[p["number"].upper()].setdefault(view, url)
    return found


def listed():
    """{catalogue number: rows} of every clearly named skull."""
    media, found, names = photographs(), defaultdict(list), defaultdict(set)
    with zipfile.ZipFile("data/raw/naturalis.zip") as z:
        table = csv.DictReader(io.TextIOWrapper(z.open("Occurrence.txt"), encoding="utf-8-sig"))
        for r in table:
            name = f"{r['genus']} {r['specificEpithet']}"
            number = r["catalogNumber"].upper()
            names[number].add(name)
            alone = r["individualCount"] in ("", "1") and r["genus"] not in ("Homo", "")
            bone = re.match("skull|skeleton", r["preparations"], re.I)
            if number in media and bone and alone and NAME.fullmatch(name) and not name.endswith(" sp"):
                for view, url in media[number].items():
                    found[number].append(
                        dict(label=SAME.get(name, name), family=r["family"], catalog=r["catalogNumber"], view=view, url=url)
                    )
    return {k: v for k, v in found.items() if len(names[k]) == 1}


def chosen(found):
    groups = defaultdict(list)
    for k, mine in found.items():
        groups[mine[0]["label"]].append(k)
    for label, skulls in groups.items():
        most = MOST if label in SPECIES else FEWER
        for k in sorted(skulls, key=lambda k: digest("E017:" + k))[:most]:
            seen = set()
            for r in found[k]:
                if r["view"] not in seen:  # one photograph per side
                    seen.add(r["view"])
                    yield r


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        start = f"Naturalis Biodiversity Center - {SERIES[sys.argv[2]]}"
        sys.exit(print(sys.argv[2], sum(1 for _ in listing(CACHE, sys.argv[2], start, True))))
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(chosen(listed()))
    for r in rows:
        r["id"] = digest(r["url"])[:16]
    write(OUT / "museum.csv", rows)
    count = Counter(r["label"] for r in rows)
    print(len(rows), "photographs", len({r["catalog"] for r in rows}), "skulls", len(count), "species")
    print({k: count[k] for k in SPECIES if count[k]}, Counter(r["view"] for r in rows))
