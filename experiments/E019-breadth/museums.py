"""Photographs of skulls in museums all over the world, for names without finds.

museums.py smithsonian  reads the register of the Smithsonian's open data store and lists every picture of a mammal that is not a page of a ledger
museums.py gbif         lists the photographs of every mammal in the other museums that GBIF knows, apart from what E018 listed and from fossils
museums.py table        writes the small pictures of the second list for kaggle/web.py of E018, which obeys every server's rules and waiting times
museums.py types        writes the skulls of the Smithsonian's type specimens for the same job, with the species of today
museums.py skulls       writes which crops of those are skulls and which side they show, after every crop was looked at
museums.py drawers      chooses which looked-at pictures of the second list teach, at most 60 of a species with its skulls in turn
museums.py names        what the tool calls the animals of the second list, results/E019/museum-names.csv
Writes runs/E019/museums/NAME.jsonl, one row a specimen. Only metadata, one file at a time, nothing kept on disk but the rows.
The pictures lie beside the register in the same store, https://registry.opendata.aws/smithsonian-open-access, and are free of copyright. Its web server
for pictures turns programs away and is not used.
"""

import csv
import json
import re
import subprocess
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

STORE = "https://smithsonian-open-access.s3-us-west-2.amazonaws.com"
AGENT = "skull-identifier-research/0.1 (open-source hobby research)"
OUT = Path("runs/E019/museums")
LEDGER = re.compile(r"NMNH-A?\d+-A?\d+(-\d{6})?")


def got(url):
    for n in range(5):
        done = subprocess.run(["curl", "-sSf", "--compressed", "-m", "180", "-A", AGENT, url], capture_output=True)
        if done.returncode == 0:
            return done.stdout
        time.sleep(5 * (n + 1))
    raise RuntimeError(f"no answer from {url} {done.stderr[-200:]}")


def pictured(line):
    r = json.loads(line)["content"]
    about, free = r["descriptiveNonRepeating"], r["freetext"]
    media = (about.get("online_media") or {}).get("media", [])
    names = [(m.get("id") or "missing").removeprefix("media:") for m in media if m.get("type") == "Images" and (m.get("usage") or {}).get("access") == "CC0"]
    names = [n for n in names if not LEDGER.fullmatch(n)]
    if not names:
        return None
    number = next((i["content"] for i in free.get("identifier", []) if i["label"] == "USNM Number"), "")
    words = lambda key: " | ".join(f"{x['label']}: {x['content']}" for x in free.get(key, []))  # noqa: E731
    return dict(record=about["record_ID"], given=about["title"]["content"], number=number, names=names, family=(r["indexedStructured"].get("tax_family") or [""])[0],
                order=(r["indexedStructured"].get("tax_order") or [""])[0], place=words("place")[:200], notes=words("notes")[:400], body=words("physicalDescription")[:200],
                types=words("objectRights")[:80] or words("objectType")[:200])  # fmt: skip


def smithsonian():
    OUT.mkdir(parents=True, exist_ok=True)
    files = re.findall(r"metadata/edan/nmnhmammals/\w+\.txt", got(f"{STORE}/?list-type=2&prefix=metadata/edan/nmnhmammals/").decode())
    start, rows, records = time.time(), [], 0
    with ThreadPoolExecutor(3) as pool:
        for n, data in enumerate(pool.map(lambda f: [pictured(x) if b"online_media" in x else None for x in got(f"{STORE}/{f}").splitlines()], files), 1):
            records += len(data)
            rows += [r for r in data if r]
            if n % 25 == 0:
                print(n, "of", len(files), records, "specimens", len(rows), "with pictures", round((time.time() - start) / 60, 1), "min", flush=True)
    (OUT / "smithsonian.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(records, "specimens,", len(rows), "with pictures,", sum(len(r["names"]) for r in rows), "pictures")


def gbif():
    """Collections that refuse programs, fossils and photographs of live animals stay out. Long lists are asked order by order, since GBIF gets slow far into one."""
    sys.path.insert(0, "experiments/E018-scarce")
    from gbif18 import KEEP, SHUT, get

    old = {json.loads(x)["url"] for x in open("runs/E018/gbif.jsonl")}
    past = re.compile(r"fossil|pal(a?)eo|pal(a?)eo?nt|earth science|NEON|iBOL|barcode of life|tissue|ledger|invertebrate", re.I)
    kinds = dict(taxonKey=359, mediaType="StillImage", basisOfRecord=["PRESERVED_SPECIMEN", "MATERIAL_SAMPLE"])
    found = get("occurrence/search", **kinds, limit=0, facet="datasetKey", facetLimit=900)["facets"][0]["counts"]
    asks, titles = [], {}
    for c in found:
        title = titles[c["name"]] = get("dataset/" + c["name"]).get("title", "?")
        if SHUT.search(title) or past.search(title):
            continue
        ask = kinds | dict(datasetKey=c["name"])
        if c["count"] <= 3000:
            asks.append((ask, c["count"]))
            continue
        for o in get("occurrence/search", **ask, limit=0, facet="familyKey", facetLimit=400)["facets"][0]["counts"]:
            asks.append((ask | dict(taxonKey=int(o["name"])), o["count"]))
    pages = [(a, s) for a, n in asks for s in range(0, n, 300)]
    print(len({a["datasetKey"] for a, _ in asks}), "collections,", sum(n for _, n in asks), "specimens,", len(pages), "pages", flush=True)
    start, rows, many = time.time(), [], Counter()
    with ThreadPoolExecutor(3) as pool:
        for n, r in enumerate(pool.map(lambda p: get("occurrence/search", **p[0], limit=300, offset=p[1]), pages), 1):
            for x in r["results"]:
                media = [dict(url=m["identifier"], caption=" ".join(str(m.get(k) or "") for k in ("title", "description")).strip()[:200], rights=m.get("license"))
                         for m in x["media"][:12] if str(m.get("identifier", "")).startswith("http") and m["identifier"] not in old]  # fmt: skip
                if media:
                    rows.append({k: x[k] for k in (*KEEP, "family", "order") if k in x} | dict(title=titles[x["datasetKey"]], media=media))
                    many[titles[x["datasetKey"]][:50]] += len(media)
            if n % 25 == 0:
                print(n, "of", len(pages), len(rows), "specimens with new pictures", round((time.time() - start) / 60, 1), "min", flush=True)
    (OUT / "gbif.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(len(rows), "specimens,", sum(many.values()), "pictures,", len({r.get("species") for r in rows}), "species", many.most_common(60))


# Servers whose robots.txt closes them to programs, and Arctos, which refused the connection after its rules had been read
CLOSED = re.compile(
    r"symbiota|leibniz-lib|drive\.google|box\.com|cvcoll|ecdysis|biodiverse-nb|biodiversidad\.gt|morphosource|biodiversitylibrary|collections\.nmnh|archive\.org|arctos|vimeo|morphobank"
)
OTHER = re.compile(r"\blive|label|ledger|\bskin|x-?ray|\bCT\b|3D|habitat|tissue|embryo|field ?note|baculum|humerus|femur", re.I)
BONE = re.compile(r"skull|crani|skelet|bone|osteo|head|kallo|schädel|dry|teeth", re.I)


def small(url):
    url = re.sub(r"/full/(max|full|![\d,]+)/0/", "/full/!1800,1800/0/", url)
    return url


def table():
    from urllib.parse import urlparse

    from skullbench.common import digest

    rows, seen, many = [], set(), Counter()
    for r in map(json.loads, open(OUT / "gbif.jsonl")):
        kept = str(r.get("preparations") or "")
        for m in r["media"]:
            host, told = urlparse(m["url"]).netloc, BONE.search(m["caption"])
            if CLOSED.search(host) or m["url"] in seen or not r.get("species") or m["url"].lower().endswith((".pdf", ".mp4", ".mp3", ".wav", ".stl", ".ply")):
                continue
            if not told and (OTHER.search(m["caption"] + " " + m["url"].rsplit("/", 1)[-1].replace("_", " ")) or kept and not BONE.search(kept)):
                continue
            seen.add(m["url"])
            rows.append(dict(id="m" + digest(m["url"])[:15], url=small(m["url"]), full=m["url"], label=r["species"], given=r.get("scientificName", ""), record=str(r["key"]),
                             number=r.get("catalogNumber", ""), source=r["title"][:60], words=(m["caption"] + " | " + kept)[:160], country=r.get("country", "")))  # fmt: skip
            many[host] += 1
    named = {v for r in csv.DictReader(open("src/skullid/world.csv")) for v in (r["name"], r["species"])}
    rows.sort(key=lambda r: (r["label"] in named, r["id"]))  # a slow server may not get through its list, so new names go first
    folder = Path("runs/E019/upload/museums")
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "museums.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pictures,", len({r["record"] for r in rows}), "specimens,", len({r["label"] for r in rows}), "species", many.most_common(40))


def number(words):
    found = re.search(r"\d+", words or "")
    return found[0].lstrip("0") if found else ""


def side_of(name):
    """The side that a picture of a type specimen shows. Numbered files begin with above, below and side, and a subspecies called dorsalis says nothing."""
    told = re.search(r"skull[_ ]?(dorsal|ventral|lateral)", name, re.I)
    if told:
        return dict(dorsal="above", ventral="below", lateral="side")[told[1].lower()]
    last = re.search(r"\D(\d{1,2})$", name)
    return {"1": "above", "2": "below", "3": "side"}.get(last and last[1], "")


def skulls():
    """Every crop was looked at on 29 December. types-look.csv keeps what is no skull or has a paper tag beside it, and the side where the name does not tell it."""
    from figshare3d import read

    look = {r["id"]: r for r in read("results/E019/types-look.csv")}
    rows = []
    for r in read("runs/E019/upload/types/types.csv"):
        seen = look.get(r["id"], dict(verdict="good", side=""))
        side = seen["side"] or side_of(r["url"].rsplit("/", 1)[-1].removesuffix(".jpg"))
        if seen["verdict"] == "good" and side:
            rows.append(dict(name=f"thumbs/{r['id']}-0.jpg", label=r["label"], record=r["record"], side=side))
    with open("runs/E019/upload/types/skulls.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pictures of", len({r["record"] for r in rows}), "skulls,", len({r["label"] for r in rows}), "species", Counter(r["side"] for r in rows))


def in_turn(rows, most, there=()):
    """At most so many pictures of a species. Every skull gives one before any gives a second, and then a side that is not there yet.
    Pictures that are there already count, and none of them comes again."""
    rows = [r for r in rows if r["name"] not in {x["name"] for x in there}] if there else rows
    chosen, skulls = [], {}
    for r in sorted(rows, key=lambda r: r["name"]):
        skulls.setdefault((r["label"], r["record"]), []).append(r)
    turns = []
    for (label, record), some in skulls.items():
        before = [x["side"] for x in there if (x["label"], x["record"]) == (label, record)]
        shown = Counter(before)
        for r in some:
            shown[r["side"]] += 1
            r["turn"] = shown[r["side"]]
        some.sort(key=lambda r: r.pop("turn"))
        turns += [(label, n, record, r) for n, r in enumerate(some, len(before))]
    many = Counter(x["label"] for x in there)
    for label, _, _, r in sorted(turns, key=lambda x: x[:3]):
        many[label] += 1
        if many[label] <= most:
            chosen.append(r)
    return chosen


def drawers(folder="drawers", before="", most=60):
    """The pictures of the other collections that passed the look, for kaggle/lift.py. Fossils and names that no database knows have no label and stay out.
    Pictures judged later go to a folder of their own beside the list before, so that the first ones need not be cut out again."""
    from figshare3d import read

    rows = [
        {k: r[k] for k in ("name", "label", "record", "side")} for r in read("runs/E019/museum-crops/verdicts.csv") if r["verdict"] == "good" and r["label"]
    ]
    some = in_turn(rows, int(most), read(before) if before else ())
    folder = Path("runs/E019/upload") / folder
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "skulls.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(some[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(some)
    print(len(some), "of", len(rows), "pictures,", len({r["record"] for r in some}), "skulls,", len({r["label"] for r in some}), "species", Counter(r["side"] for r in some))


def types():
    """The database states the number of nearly every type specimen, which settles its species. Titles in GBIF name the side, but only the store has
    names for its files. Numbered files of one animal begin with the three pictures of the skull, so of those only the first three are asked for."""
    from figshare3d import matched
    from today import kept_as, species

    from skullbench.common import digest

    about = {number(r["catalogNumber"]): r for r in map(json.loads, open("runs/E019/types/records.jsonl"))}
    rows = []
    for r in map(json.loads, open(OUT / "smithsonian.jsonl")):
        n = number(r["number"])
        settled = kept_as("USNM", n) if n in about else ""
        today = settled or species(r["given"]) or species(about[n]["species"] if n in about else "")
        for name in r["names"]:
            if re.search(r"label|skin|mandib|tag|ledger|catalog|IMG_|DSC|hide|pelt|live", name, re.I):
                continue
            last = re.search(r"\D(\d)$", name)
            if not re.search(r"skull|crani", name, re.I) and (n not in about or last and int(last[1]) > 3):
                continue
            rows.append(dict(id="t" + digest(name)[:15], url=f"{STORE}/media/nmnh/{name}.jpg", full="", label=today, given=r["given"], record="USNM " + n, number=n,
                             source="Smithsonian", words=name.removeprefix("NMNH-")[:120], country=r["place"][:80], view=side_of(name),
                             settled=int(bool(settled))))  # fmt: skip
    called = {r["given"]: r for r in matched(Counter(r["label"] for r in rows))}
    for r in rows:
        r["today"], r["label"] = called[r["label"]]["today"], called[r["label"]]["label"]
    lost = sorted({r["given"] for r in rows if not r["label"]})
    rows = [r for r in rows if r["label"]]
    folder = Path("runs/E019/upload/types")
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "types.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "pictures of", len({r["record"] for r in rows}), "skulls,", len({r["label"] for r in rows}), "species, no name of today for", lost)
    print(Counter(r["view"] for r in rows), Counter(r["settled"] for r in rows))


def names():
    from figshare3d import matched, read

    rows = matched(Counter(r["label"] for r in read("runs/E019/upload/museums/museums.csv")))
    with open("results/E019/museum-names.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows), "names,", sum(bool(r["tool"]) for r in rows), "known to the tool,", len({r["label"] for r in rows if r["label"] and not r["tool"]}), "new")
    print("nothing found", [r["given"] for r in rows if not r["today"]])
    print("by the ending", [(r["given"], r["today"]) for r in rows if r["way"] == "same ending"])


if __name__ == "__main__":
    dict(smithsonian=smithsonian, gbif=gbif, table=table, types=types, skulls=skulls, names=names, drawers=drawers)[sys.argv[1]](*sys.argv[2:])
