"""Skulls on small websites and Wikimedia Commons outside the Naturalis gift, as one table for the download.

Writes runs/E018/sites.jsonl and runs/E018/upload/sites/sites.csv. One physical skull has one name in "skull", taken from the page or the file
name, since several pictures of it follow each other.
"""

import csv
import json
import re
import time
from collections import Counter
from pathlib import Path

from skullaudit.commons import ask
from skullaudit.words import NAMES
from skullbench.common import digest

OUT = Path("runs/E018")
LATIN = re.compile(r"\(([A-Z][a-z]+ [a-z]+)")
VIEW = dict(lateral="side", dorsal="above", ventral="below")
NOTBONE = re.compile(r"\bjaw\b|mandib|lower_|\bltr\b|\butr\b|feet|foot|hand|skin|bacul|D.model|3D|drawing|\(IA |\.pdf|print|plate|zoologica|1700|18\d\d|19[01]\d", re.I)


def lines(name):
    path = OUT / name
    return [json.loads(x) for x in path.open()] if path.exists() else []


def said(text):
    return next((v for k, v in VIEW.items() if k in text.lower()), "")


def skullbase():
    for r in lines("site-skullbase.info.jsonl"):
        name = LATIN.search(r["alt"])
        if name and "/skulls/" in r["url"] and "_mod" not in r["url"] and not NOTBONE.search(r["alt"]):
            yield dict(source="Skull Base", label=name[1], skull=r["url"].rsplit("/", 2)[1], view=said(r["alt"]), url=r["url"])


def michigan():
    for r in lines("site-animaldiversity.org.jsonl"):
        name = re.search(r"/accounts/([A-Z][a-z]+)_([a-z]+)/", r["page"])
        if name and "/collections/" in r["url"] and not NOTBONE.search(r["url"]):
            label, url = f"{name[1]} {name[2]}", re.sub(r"/small\.jpg$", "/medium.jpg", r["url"])
            yield dict(source="Animal Diversity Web", label=label, skull=f"{label} {re.sub(r'[^0-9]', '', url.split('/')[-2])}", view=said(url), url=url)


SWEDISH = {
    "hermelin": "Mustela erminea", "vessla": "Mustela nivalis", "iller": "Mustela putorius", "mard": "Martes martes", "mink": "Neogale vison", "ekorre": "Sciurus vulgaris",
    "mullvad": "Talpa europaea", "igelkott": "Erinaceus europaeus", "radjur": "Capreolus capreolus", "vildsvin": "Sus scrofa", "tamsvin": "Sus scrofa", "get": "Capra hircus",
    "far": "Ovis aries", "hast": "Equus caballus", "ko": "Bos taurus", "varg": "Canis lupus", "baver": "Castor fiber", "falthare": "Lepus europaeus", "gravling": "Meles meles",
    "bisam": "Ondatra zibethicus", "mardhund": "Nyctereutes procyonoides", "rav": "Vulpes vulpes", "utter": "Lutra lutra", "tamkanin": "Oryctolagus cuniculus", "vildkanin": "Oryctolagus cuniculus",
    "tamkatt": "Felis catus", "brun-ratta": "Rattus norvegicus", "skogshare": "Lepus timidus", "lodjur": "Lynx lynx", "jarv": "Gulo gulo", "fjallrav": "Vulpes lagopus",
    "vattensork": "Arvicola amphibius", "fjallammel": "Lemmus lemmus", "lejon": "Panthera leo",
}  # fmt: skip


def stockholm():
    """One skull of every Nordic mammal in all views, by the Swedish Museum of Natural History."""
    for r in lines("site-www.nrm.se.jsonl"):
        page, alt = r["page"].rstrip("/").split("/")[-1], r["alt"].lower()
        view = next((v for k, v in dict(ovansida="above", undersida="below", sida="side").items() if k in alt), "")
        if page in SWEDISH and view and not alt.startswith("underkäke") and "underkäkens" not in alt:
            yield dict(source="Swedish Museum of Natural History", label=SWEDISH[page], skull=page, view=view, url=r["url"], words=r["alt"])


def wills():
    """Will's own skulls and those that people sent him. Names are read by a person later."""
    for r in lines("site-www.skullsite.co.uk.jsonl"):
        if "150.jpg" in r["url"] or "Images/" in r["url"] or "logo" in r["alt"]:
            asked = "Queries/" in r["url"]
            if not asked:
                continue
            large = re.sub(r"/small/x(.+?)_150\.jpg.*", r"/\1.jpg", r["url"])
            yield dict(source="Will's Skull Page, sent in", label="", skull=large.rsplit("/", 1)[1], view="", url=large, small=r["url"], words=r["after"])
        elif "_200" not in r["url"]:
            yield dict(source="Will's Skull Page", label="", skull=r["page"].rsplit("/", 1)[1], view=said(r["alt"] + r["after"][:80]), url=r["url"], words=(r["title"] + " " + r["after"])[:160])


def commons():
    path = OUT / "commons-cats.json"
    files = sorted({f for some in json.loads(path.read_text()).values() for f in some}) if path.exists() else []
    files = [f for f in files if "Naturalis Biodiversity Center" not in f and re.search(r"\.(jpe?g|png)$", f, re.I) and not NOTBONE.search(f)]
    held = OUT / "commons-urls.json"
    known = json.loads(held.read_text()) if held.exists() else {}
    todo = [f for f in files if f not in known]
    for i in range(0, len(todo), 50):
        found = ask(dict(action="query", titles="|".join(todo[i : i + 50]), prop="imageinfo|categories", iiprop="url|size", iiurlwidth=1280, cllimit=500), tries=10)
        for p in found["query"]["pages"].values():
            if "imageinfo" in p:
                info = p["imageinfo"][0]
                known[p["title"]] = [info.get("thumburl") or info["url"], " | ".join(c["title"][9:] for c in p.get("categories", []))]
        held.write_text(json.dumps(known, ensure_ascii=False))
        time.sleep(1)
    for f in files:
        if f in known:
            url, cats = known[f]
            words = f[5:] + " " + cats
            name = next((k for k, p in NAMES.items() if re.search(p, words, re.I)), "")
            latin = re.search(r"\b([A-Z][a-z]{3,} [a-z]{4,})", f[5:])
            yield dict(source="Wikimedia Commons", label=latin[1] if latin else name, guess=name, skull=re.sub(r"[ _-]*\(?\d{1,2}\)?(?= MWNH|\.\w+$)", "", f[5:]), view=said(words), url=url, words=words[:200])


if __name__ == "__main__":
    found = {}
    for some in (skullbase, michigan, stockholm, wills, commons):
        for r in some():
            found.setdefault(r["url"], r | dict(id="site-" + digest(r["url"])[:16]))
    (OUT / "sites.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found.values()))
    folder = OUT / "upload/sites"
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "sites.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["id", "url"])
        w.writerows((r["id"], r["url"]) for r in found.values())
    print(len(found), Counter(r["source"] for r in found.values()), Counter(r["label"] for r in found.values()).most_common(40))
