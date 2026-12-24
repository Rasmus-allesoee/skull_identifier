"""One table of small pictures to sort by view, from every portal that E018 has listed so far.

Writes runs/E018/upload/pictures/pictures.csv with id and url for the download, and runs/E018/pictures.jsonl with all that is known.
"""

import csv
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

from skullbench.common import digest

OUT = Path("runs/E018")
# Sound pictures, old maps and animals counted alive on rocks. No skull will be found there.
WITHOUT = re.compile(r"Historical Vertebrate|Harbor Seals|OBSEA|Earth Guardians|Seal Observation|Hedgehogs of Ireland|Léon le hérisson|Beaver Survey|gigafire|landscapes in VIC", re.I)


def small(url):
    """The same photograph in a size that is enough to tell what it shows."""
    host = urlparse(url).netloc
    if host == "live.staticflickr.com":
        return re.sub(r"(_[a-z])?\.jpg$", "_n.jpg", url)
    if host == "image.laji.fi":
        return re.sub(r"\.jpe?g$", "_large.jpg", url, flags=re.I)
    if host.startswith("nmnhs.collections"):
        return url.replace("&type=O", "&type=T") + "&scale=400"
    if host == "naturbasenimg.blob.core.windows.net":
        return url.replace("/obsfoto/obsfoto_", "/art-galleri-sm/agsm_obsfoto_")
    if host.startswith("iiif."):
        return url.replace("/full/max/", "/full/!500,500/")
    return url


def lines(name):
    path = OUT / name
    return [json.loads(x) for x in path.open()] if path.exists() else []


def listed():
    for r in lines("gbif.jsonl"):
        if WITHOUT.search(r["title"]) or "vimeocdn" in r["url"] or not r["url"].startswith("http"):
            continue
        kind = "museum" if r["basisOfRecord"] in ("PRESERVED_SPECIMEN", "FOSSIL_SPECIMEN", "MATERIAL_SAMPLE") else "find"
        words = " ".join(str(r.get(k) or "") for k in ("caption", "occurrenceRemarks", "preparations"))
        yield dict(source=r["title"], kind=kind, label=r.get("species") or r.get("scientificName") or "", record=str(r["key"]), who=str(r.get("recordedBy") or r.get("catalogNumber") or ""),
                   number=r.get("catalogNumber"), date=str(r.get("eventDate") or "")[:10], country=r.get("country"), url=r["url"], words=words[:300])  # fmt: skip
    for name in ("naturbasen-cases.jsonl", "naturbasen-species.jsonl"):
        for r in lines(name):
            yield dict(source="Naturbasen", kind="find", label=r["label"], record=str(r["record"]), who=str(r["who"]), date=r["date"], country="Denmark", url=r["url"], words=r.get("words", ""))
    for r in lines("rusmam.jsonl"):
        if not r["copy"]:
            yield dict(source="Mammals of Russia", kind="find", label=r["label"], record=r["id"], who="", date="", country="Russia", url=r["url"], words=r["words"])


if __name__ == "__main__":
    found = {}
    for r in listed():
        found.setdefault(r["url"], r | dict(id=digest(r["url"])[:16]))
    (OUT / "pictures.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found.values()))
    folder = OUT / "upload/pictures"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "pictures.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "url"])
        w.writerows((r["id"], small(u)) for u, r in found.items())
    print(len(found), Counter(r["source"][:40] for r in found.values()).most_common(14), Counter(r["kind"] for r in found.values()))
