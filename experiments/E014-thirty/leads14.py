"""iNaturalist leads for 30 labels and for species kept off the list. Metadata only here.

leads14.py [--fetch A/B]. European observations come first, newest first, because uploads
after April 2024 cannot be in BioCLIP 2's training data. Cached pages are never refetched.
"""

import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

RAW = Path("data/raw/e014")
API = "https://api.inaturalist.org/v2/observations"
FIELDS = (
    "(id:!t,created_at:!t,quality_grade:!t,place_ids:!t,description:!t,user:(id:!t),"
    "taxon:(id:!t,name:!t,ancestor_ids:!t),photos:(url:!t,license_code:!t,attribution:!t))"
)
EUROPE = 97391
OLD = {
    "Vulpes vulpes": 42069,
    "Martes foina": 41800,
    "Martes martes": 41796,
    "Mustela nivalis": 569428,
    "Sciurus vulgaris": 46001,
    "Myotis mystacinus": 40314,
    "Pipistrellus pipistrellus": 40364,
    "Plecotus auritus": 40416,
}
NEW = {
    "Meles meles": 855297,
    "Mustela erminea": 41808,
    "Mustela putorius": 41812,
    "Neogale vison": 1264432,
    "Lutra lutra": 41850,
    "Erinaceus europaeus": 43042,
    "Talpa europaea": 46970,
    "Lepus europaeus": 43128,
    "Oryctolagus cuniculus": 43151,
    "Capreolus capreolus": 42184,
    "Cervus elaphus": 204113,
    "Sus scrofa": 42134,
    "Ovis aries": 121578,
    "Felis catus": 118552,
    "Canis familiaris": 47144,
    "Nyctereutes procyonoides": 855311,
    "Phoca vitulina": 41708,
    "Halichoerus grypus": 41733,
    "Sciurus carolinensis": 46017,
    "Rattus norvegicus": 44576,
    "Ondatra zibethicus": 45763,
    "Castor fiber": 43793,
}
# Plausible finds that stay off the list, to see what the identifier does with them.
OUTSIDE = {
    "Procyon lotor": 41663,
    "Bos taurus": 74113,
    "Equus caballus": 209233,
    "Capra hircus": 123070,
    "Alces alces": 522193,
    "Rangifer tarandus": 42199,
    "Dama dama": 42161,
    "Muntiacus reevesi": 42187,
    "Vulpes lagopus": 233598,
    "Lepus timidus": 55908,
    "Rattus rattus": 44575,
    "Myocastor coypus": 43997,
}
TAXA = OLD | NEW | OUTSIDE
ROUTES = {
    "bone": dict(term_id=22, term_value_id=27),
    "project": dict(project_id=488),
    "text": dict(q="skull"),
}
PAGES = 3
ENOUGH = 200  # below this many European observations the rest of the world joins


def page(label, route, area, n, fetch):
    path = RAW / f"{label.replace(' ', '-').lower()}-{route}-{area}-{n}.json"
    if not path.exists():
        if not fetch:
            return None
        query = dict(ROUTES[route], taxon_id=TAXA[label], photos="true", per_page=200, page=n)
        query |= dict(order_by="created_at", order="desc", fields=FIELDS)
        if area == "europe":
            query["place_id"] = EUROPE
        cmd = ["curl", "-fsS", "--compressed", "--max-time", "90", API + "?" + urlencode(query)]
        raw = subprocess.check_output(cmd)
        json.loads(raw)
        path.write_bytes(raw)
        time.sleep(1)
    return json.loads(path.read_bytes())


def observations(label, fetch=False):
    """All cached observations by id, with whether they are European."""
    found, first = {}, 0
    for area in ("europe", "world"):
        if area == "world" and first >= ENOUGH:
            break
        for route in ROUTES:
            for n in range(1, PAGES + 1):
                data = page(label, route, area, n, fetch)
                if data is None:
                    break
                if n == 1 and route == "bone" and area == "europe":
                    first = data["total_results"]
                for r in data["results"]:
                    if r["taxon"]["id"] == TAXA[label] or TAXA[label] in r["taxon"]["ancestor_ids"]:
                        found.setdefault(str(r["id"]), r)
                if n * 200 >= data["total_results"]:
                    break
    return found


if __name__ == "__main__":
    part, parts = map(int, sys.argv[2].split("/")) if "--fetch" in sys.argv else (0, 1)
    for i, label in enumerate(TAXA):
        if i % parts != part:
            continue
        got = observations(label, "--fetch" in sys.argv).values()
        europe = [r for r in got if EUROPE in r.get("place_ids", [])]
        late = [r for r in got if r["created_at"] >= "2024-05-01"]
        people = len({r["user"]["id"] for r in got})
        print(f"{label:26}", len(got), "europe", len(europe), "late", len(late), "people", people, flush=True)
