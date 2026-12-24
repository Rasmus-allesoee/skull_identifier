"""Every photograph GBIF knows of the listed mammals and their relatives, apart from two portals.

iNaturalist was searched in E015 to E017 and Observation.org asks AI agents to stay away, so both are
left out, together with camera traps and scanned ledgers. Metadata only, one cached page at a time.

gbif18.py plan      counts photographs per name and dataset
gbif18.py fetch A/B reads every page of one share
gbif18.py list      writes runs/E018/gbif.jsonl, one row a photograph
"""

import gzip
import json
import re
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

from skullid.species import SPECIES

API = "https://api.gbif.org/v1/"
ROOT = Path("data/raw/e018/gbif")
PLAN = Path("runs/E018/gbif-plan.json")
OUT = Path("runs/E018/gbif.jsonl")
OLD = {  # name in GBIF where it differs from ours
    "Canis familiaris": "Canis lupus familiaris",
    "Neogale vison": "Neovison vison",
}
# Relatives whose skulls look nearly the same, and the bats as a whole.
MORE = """Mustela|Martes|Talpa|Erinaceus|Sciurus|Neogale|Chiroptera|Lutra|Castor|Lepus|Meles|Dama dama|Capra hircus|Vulpes|Canis""".split("|")
DEEP = 9_000
SHUT = re.compile(r"iNaturalist|Observation\.org|NMNH Extant|Naturalis|Xeno-canto|camera ?trap|Natural History Museum \(London\)|Muséum national|luxembourg national monitoring|farmland bird survey", re.I)
KEEP = ("key datasetKey species scientificName basisOfRecord catalogNumber occurrenceID recordedBy eventDate country "
        "decimalLatitude decimalLongitude occurrenceRemarks preparations institutionCode collectionCode sex lifeStage").split()


def get(path, **q):
    url = API + path + ("?" + urlencode(q, doseq=True) if q else "")
    for n in range(9):
        done = subprocess.run(["curl", "-sS", "--compressed", "-m", "60", url], capture_output=True)
        try:
            found = json.loads(done.stdout)
            if isinstance(found, dict):  # a bare list means that it is busy
                return found
        except json.JSONDecodeError:
            pass
        time.sleep(6 * (n + 1))
    raise RuntimeError("GBIF did not answer " + url)


def plan():
    names = [OLD.get(n, n) for n in SPECIES] + MORE
    titles, jobs = {}, []

    def look(name):
        # Several genera share a name with other animals, so the class and rank are stated.
        rank = dict(rank="GENUS") if name in MORE[:11] + MORE[13:] and name != "Chiroptera" else {}
        found = get("species/match", name=name, kingdom="Animalia", phylum="Chordata", **{"class": "Mammalia"}, **rank)
        assert found["matchType"] == "EXACT", (name, found)
        r = get("occurrence/search", taxonKey=found["usageKey"], mediaType="StillImage", limit=0, facet="datasetKey", facetLimit=900)
        return name, found["usageKey"], r["facets"][0]["counts"] if r["facets"] else []

    with ThreadPoolExecutor(6) as pool:
        found = list(pool.map(look, names))
        keys = sorted({c["name"] for _, _, counts in found for c in counts})
        titles = dict(zip(keys, pool.map(lambda k: get("dataset/" + k).get("title", "?"), keys), strict=True))
    for name, taxon, counts in found:
        for c in counts:
            if not SHUT.search(titles[c["name"]]):
                jobs.append(dict(name=name, taxon=taxon, dataset=c["name"], title=titles[c["name"]], count=c["count"]))
    PLAN.write_text(json.dumps(jobs))
    tally = Counter()
    for j in jobs:
        tally[j["name"]] += j["count"]
    print(tally.most_common(), sum(tally.values()))


def pages():
    # GBIF gets very slow far into a long answer, so small lists come first and long ones are cut.
    for j in sorted(json.loads(PLAN.read_text()), key=lambda j: j["count"]):
        for start in range(0, min(j["count"], DEEP), 300):
            yield j, start, ROOT / j["dataset"] / f"{j['taxon']}-{start}.json.gz"


def fetch(share):
    mine, of = map(int, share.split("/"))
    todo = [p for i, p in enumerate(pages()) if i % of == mine and not p[2].exists()]

    def one(p):
        j, start, path = p
        r = get("occurrence/search", taxonKey=j["taxon"], datasetKey=j["dataset"], mediaType="StillImage", limit=300, offset=start)
        rows = [{k: x[k] for k in KEEP if k in x} | dict(media=[m for m in x["media"] if m.get("identifier")]) for x in r["results"]]
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.write_bytes(gzip.compress(json.dumps(rows).encode(), mtime=0))
        part.replace(path)

    with ThreadPoolExecutor(3) as pool:
        for n, _ in enumerate(pool.map(one, todo), 1):
            if n % 100 == 0:
                print(n, "of", len(todo), flush=True)
    print("done", len(todo))


def rows():
    seen = set()
    for j, _, path in pages():
        if not path.exists():
            continue
        for r in json.loads(gzip.decompress(path.read_bytes())):
            if r["key"] in seen or r["basisOfRecord"] == "MACHINE_OBSERVATION":
                continue
            seen.add(r["key"])
            for i, m in enumerate(r["media"][:12]):
                if m.get("type") in (None, "StillImage"):
                    yield r | dict(media=None, title=j["title"], photo=i, url=m["identifier"], rights=m.get("license"),
                                   caption=" ".join(str(m.get(k) or "") for k in ("title", "description")).strip())


if __name__ == "__main__":
    if sys.argv[1] == "plan":
        plan()
    elif sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    else:
        found = list(rows())
        with OUT.open("w") as f:
            for r in found:
                f.write(json.dumps(r) + "\n")
        print(len(found), Counter(r["title"][:50] for r in found).most_common(60))
