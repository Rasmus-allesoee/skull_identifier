"""Photographs on the open portal Mammals of Russia, by species. One page at a time, metadata only.

rusmam18.py writes runs/E018/rusmam.jsonl. Copies from iNaturalist are marked, since they were seen before.
"""

import html
import json
import re
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode

from skullaudit.robots import AGENT

ROOT = Path("data/raw/e018/rusmam")
SPECIES = {
    1: "Erinaceus europaeus", 3: "Erinaceus roumanicus", 35: "Talpa europaea", 37: "Talpa caucasica", 38: "Talpa altaica",
    100: "Mustela erminea", 101: "Mustela putorius", 103: "Mustela eversmanii", 106: "Mustela nivalis", 104: "Mustela sibirica", 105: "Mustela altaica",
    102: "Mustela lutreola", 329: "Neogale vison", 110: "Martes martes", 109: "Martes foina", 111: "Martes zibellina", 206: "Sciurus vulgaris",
    47: "Myotis mystacinus", 51: "Myotis brandtii", 45: "Myotis myotis", 46: "Myotis blythii", 54: "Myotis dasycneme", 55: "Myotis daubentonii",
    56: "Myotis petax", 60: "Myotis nattereri", 66: "Pipistrellus pipistrellus", 67: "Pipistrellus pygmaeus", 68: "Pipistrellus kuhlii", 69: "Pipistrellus nathusii",
    76: "Plecotus auritus", 78: "Plecotus austriacus", 79: "Plecotus ognevi", 63: "Nyctalus noctula", 81: "Eptesicus nilssonii", 83: "Eptesicus serotinus", 84: "Vespertilio murinus",
    114: "Meles meles", 113: "Meles leucurus", 115: "Lutra lutra", 94: "Vulpes vulpes", 93: "Nyctereutes procyonoides", 222: "Castor fiber", 331: "Ondatra zibethicus",
    202: "Lepus europaeus", 205: "Lepus timidus", 325: "Oryctolagus cuniculus", 148: "Alces alces", 146: "Capreolus capreolus", 144: "Cervus elaphus", 142: "Sus scrofa",
    130: "Phoca vitulina", 122: "Halichoerus grypus", 316: "Rattus norvegicus", 345: "Canis familiaris", 355: "Felis catus", 339: "unknown",
}  # fmt: skip


def page(number, n):
    path = ROOT / f"{number}-{n}.html"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        asked = urlencode({"PhotoSearch[speciesId]": number, "PhotoSearch[quality]": "all", "page": n})
        done = subprocess.run(["curl", "-sSL", "-m", "60", "-A", AGENT, "https://rusmam.ru/photo/index?" + asked], capture_output=True)
        path.write_bytes(done.stdout)
        time.sleep(1)
    return path.read_text(errors="replace")


def photos(number):
    out, n = {}, 1
    while True:
        text = page(number, n)
        found = re.split(r'<div class="photo-item jsPhoto" data-key="', text)[1:]
        new = 0
        for part in found:
            key = part.split('"')[0]
            src = re.search(r'src="(https://rusmam.ru/static/[^"?]+)', part)
            words = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", part)).split())
            if src and key not in out:
                new += 1
                out[key] = dict(id=f"rusmam-{key}", label=SPECIES[number], url=src[1], words=words[:600], copy="inaturalist" in part.lower())
        if not new or n >= 60:
            return list(out.values())
        n += 1


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        found = [r for some in pool.map(photos, SPECIES) for r in some]
    Path("runs/E018/rusmam.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found))
    print(len(found), "photographs", sum(r["copy"] for r in found), "copies from iNaturalist")
