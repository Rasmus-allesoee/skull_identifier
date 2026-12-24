"""Records of mammals from Artportalen by the official search of SLU Artdatabanken, as text only.

artportalen18.py fetch | count. Needs a key in ~/.skull/artportalen, which is never printed. The pictures lie on www.artportalen.se, whose
robots.txt turns every program away, so none is fetched. The list shows how many skulls are there and whether asking for them is worthwhile.
"""

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from skullaudit.words import SKULL
from skullbench.common import digest

OUT = Path("runs/E018/artportalen.jsonl")
BASE = "https://api.artdatabanken.se/species-observation-system/v1/Observations/"
MAMMALS = 4000107
FIELDS = ["taxon.scientificName", "occurrence.media", "occurrence.associatedMedia", "occurrence.occurrenceRemarks", "occurrence.activity", "occurrence.reportedBy", "occurrence.occurrenceId", "event.startDate", "identification.verified"]
BONES = re.compile(r"krani|skall[ea]|skalle|kadaver|skelett|\bben(rester|bit)|\bkäk|dödskalle", re.I)


def ask(path, body):
    key = Path("~/.skull/artportalen").expanduser().read_text().strip()
    heads = {"Ocp-Apim-Subscription-Key": key, "X-Api-Version": "1.5", "Content-Type": "application/json", "X-Requesting-System": "skull-identifier"}
    for wait in (5, 20, 60, 120, 0):
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + path, json.dumps(body).encode(), heads), timeout=90) as got:
                return json.load(got)
        except OSError as e:
            if not wait or getattr(e, "code", 500) in (400, 401, 403):
                raise
            time.sleep(wait)


def fetch():
    want = dict(dataProvider=dict(ids=[1]), taxon=dict(ids=[MAMMALS], includeUnderlyingTaxa=True), output=dict(fields=FIELDS))
    cursor, seen, kept = None, 0, 0
    with OUT.with_suffix(".part").open("w") as f:
        while True:
            path = "SearchByCursor?take=2500&sortBy=modified&sortOrder=Asc" + (f"&cursor={urllib.parse.quote(cursor, safe='')}" if cursor else "")
            page = ask(path, want)
            for r in page["records"]:
                o, words = r["occurrence"], r["occurrence"].get("occurrenceRemarks") or ""
                # Artportalen names its picture pages in associatedMedia and leaves media empty.
                media = [m["identifier"] for m in o.get("media") or [] if m.get("identifier")] or re.findall(r"https?://[^\s;,|]+", o.get("associatedMedia") or "")
                seen += 1
                if media or BONES.search(words):
                    kept += 1
                    f.write(json.dumps(dict(record=o["occurrenceId"].split(":")[-1], label=r["taxon"].get("scientificName"), who=digest("artportalen " + (o.get("reportedBy") or ""))[:12],
                                            date=r["event"]["startDate"][:10], activity=(o.get("activity") or {}).get("value"), words=words, media=media), ensure_ascii=False) + "\n")  # fmt: skip
            cursor = page.get("nextCursor")
            print(seen, "of", page["totalCount"], kept, "kept", flush=True)
            if not cursor or not page["records"]:
                break
            time.sleep(0.5)
    OUT.with_suffix(".part").rename(OUT)


def count():
    rows = {r["record"]: r for r in map(json.loads, OUT.open())}.values()
    table, hosts = defaultdict(Counter), Counter()
    for r in rows:
        told, dead = bool(BONES.search(r["words"]) or SKULL.search(r["words"])), "död" in (r["activity"] or "") or "död" in r["words"].lower()
        table[r["label"]]["photographed"] += bool(r["media"])
        table[r["label"]]["bones named"] += told
        table[r["label"]]["both"] += told and bool(r["media"])
        table[r["label"]]["pictures"] += len(r["media"]) if told else 0
        table[r["label"]]["dead with a photograph"] += dead and bool(r["media"])
        hosts.update(urllib.parse.urlparse(m).netloc for m in r["media"])
    print(hosts.most_common(6))
    for k, c in sorted(table.items(), key=lambda x: -x[1]["both"])[:45]:
        print(f"{k or '?':32}", dict(c))


if __name__ == "__main__":
    dict(fetch=fetch, count=count)[sys.argv[1]]()
