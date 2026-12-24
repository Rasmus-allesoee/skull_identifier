"""Mammal photographs on Naturbasen, Denmark's nature portal, read from its public lists without signing in.

naturbasen18.py cases     every photograph that somebody asked to have named, with the question
naturbasen18.py species   every photograph of the listed mammals
Metadata only, one cached page at a time. robots.txt allows /umbraco/api/ apart from its advertisements.
"""

import json
import re
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlencode

from skullaudit.robots import AGENT

API = "https://www.naturbasen.dk/umbraco/api/species/"
IMAGES = "https://naturbasenimg.blob.core.windows.net/obsfoto/"
ROOT = Path("data/raw/e018/naturbasen")
SIZE = 200


def page(name, call, asked, offset):
    path = ROOT / f"{name}-{offset}.json"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        url = API + call + "?" + urlencode(dict(mode=0, topN=100000, offset=offset, pageSize=SIZE) | asked)
        for n in range(4):
            done = subprocess.run(["curl", "-sS", "-m", "60", "-A", AGENT, url], capture_output=True)
            try:
                found = json.loads(done.stdout)
                if isinstance(found, list):
                    path.write_text(json.dumps(found, ensure_ascii=False))
                    break
            except json.JSONDecodeError:
                pass
            time.sleep(5 * (n + 1))
        else:
            return None
        time.sleep(1)
    return json.loads(path.read_text())


def every(name, call, asked, most=60_000):
    for offset in range(0, most, SIZE):
        found = page(name, call, asked, offset)
        if not found:
            return
        yield from found


def cases():
    return every("cases", "GetSpeciesPhotosIkkeArtsbestemt", dict(taxFilter="Artsbestemmelse", taxID=2, galleri="seneste"))


if __name__ == "__main__":
    if sys.argv[1] == "cases":
        found = {r["FilnavnAzure"]: r for r in cases()}
        out = [dict(id="naturbasen-" + re.sub(r"\W", "", k)[-28:-3], label=(r["Latin"] or "").strip(), danish=r["Artsnavn"], url=IMAGES + k, record=r["ObsID"],
                    who=r["FotografID"], date=r["ObsDato"], checked=r["Kvalitetssikret"], art=r["ArtsID"], words=f"{r['Artsbestemmelse_titler'] or ''} {r['ObsKom'] or ''}") for k, r in found.items() if k]  # fmt: skip
        Path("runs/E018/naturbasen-cases.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
        print(len(out), "photographs", Counter(r["label"] for r in out).most_common(60))
        bones = [r for r in out if re.search(r"krani|skelet|knogle|kæbe|skalle|tænder|tand", r["words"], re.I)]
        print(len(bones), "with a word for bone", Counter(r["label"] for r in bones).most_common(50))
    else:
        numbers = {r["label"]: r["art"] for r in map(json.loads, open("runs/E018/naturbasen-cases.jsonl"))}
        out = []
        for name in sys.argv[2:]:
            if name in numbers:
                some = list(every(f"art-{numbers[name]}", "GetSpeciesPhotos", dict(taxFilter="Art", taxID=numbers[name], galleri="seneste", sort="desc")))
                print(name, len(some), flush=True)
                out += [dict(id="naturbasen-" + re.sub(r"\W", "", r["FilnavnAzure"])[-28:-3], label=name, url=IMAGES + r["FilnavnAzure"], record=r["ObsID"], who=r["FotografID"], date=r["ObsDatoStr"]) for r in some if r["FilnavnAzure"]]
        Path("runs/E018/naturbasen-species.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
        print(len(out))
