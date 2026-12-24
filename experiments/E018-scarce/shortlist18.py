"""New pictures that probably show a skull, for the full-size download and for a person's eyes.

shortlist18.py full    likely skulls of the portals at full size, as runs/E018/upload/shortlist/shortlist.csv
shortlist18.py portals NAME  sheets for what the portals and their museums hold, after the rough and the finer sort
shortlist18.py review NAME  numbered sheets for the crops that came back, as runs/E018/upload/review/review.csv
The chance comes from the sorting model of E017, which never sees a name. Scarce species pass with less.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from skullaudit.words import NAMES
from skullbench.common import digest
from skullid.species import SPECIES

OUT = Path("runs/E018")
SCARCE = ("Mustela", "Martes", "Neogale", "Talpa", "Erinaceus", "Myotis", "Plecotus", "Pipistrellus", "Eptesicus", "Nyctalus", "Vespertilio", "Sciurus vulgaris")
SAME = {"Mustela vison": "Neogale vison", "Neovison vison": "Neogale vison", "Canis lupus": "Canis lupus", "Equus ferus": "Equus caballus", "Felis silvestris": "Felis silvestris"}
VIEWS = ("below", "above", "side")
ALWAYS = ("Skull Base", "Swedish Museum of Natural History", "Animal Diversity Web")


def known():
    """Everything listed by any search, by the name of its small picture."""
    out = {}
    for name in ("pictures.jsonl", "web.jsonl", "sites.jsonl"):
        for line in (OUT / name).open():
            r = json.loads(line)
            out["web/" + r["id"] + ".jpg"] = r | dict(list=name.split(".")[0])
    return out


def chances():
    out = {}
    for path in sorted(OUT.glob("sort-*/web-chances.csv")):
        for r in csv.DictReader(path.open()):
            c = {v: float(r[v]) for v in VIEWS}
            out[r["name"]] = max(c, key=c.get), 1 - float(r["none"])
    return out


def welcome(r):
    """False for a picture host whose own site turns us away. The download missed one of eBay's."""
    return "ebaystatic.com" not in r["url"]


def scarce(label):
    return label.startswith(SCARCE)


def named(r):
    label = r.get("label") or r.get("name") or ""
    return SAME.get(label, label)


def write(folder, rows, keys):
    path = OUT / "upload" / folder
    path.mkdir(parents=True, exist_ok=True)
    with (path / f"{folder}.csv").open("w") as f:
        w = csv.DictWriter(f, keys, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    have, sure = known(), chances()
    some = [have[n] | dict(file=n, view=v, chance=c, label=named(have[n])) for n, (v, c) in sure.items() if n in have and welcome(have[n])]
    print(len(sure), "sorted", len(some), "known")
    for source, n in Counter(r["source"] for r in some).most_common(25):
        mine = [r for r in some if r["source"] == source]
        print(f"{source[:50]:50} {n:7}", *(f"{sum(r['chance'] >= t for r in mine):6}" for t in (0.3, 0.5, 0.7, 0.9)))
    if sys.argv[1] == "full":
        keep = [r for r in some if r["list"] == "pictures" and r["chance"] >= (0.3 if scarce(r["label"]) else 0.6)]
        print(len(keep), Counter(r["label"] for r in keep).most_common(50))
        write("shortlist", keep, ["id", "url"])
    if sys.argv[1] == "review":
        first = {k: i for i, k in enumerate(NAMES)}
        seen = {r["name"] for p in OUT.glob("upload/review*/review*.csv") for r in csv.DictReader(p.open())}
        keep = [r for r in some if r["file"] not in seen and r["chance"] >= (0.3 if scarce(r["label"]) else 0.5)]
        keep = [r for r in keep if r["label"] in SPECIES or r["label"] == "Capra hircus" or scarce(r["label"])]
        # American martens fill whole drawers in Vancouver, and common species have thousands of finds. Finds and
        # collections that show one skull a species are always kept, the rest in hash order up to a limit.
        count, some = Counter(), []
        for r in sorted(keep, key=lambda r: (r.get("kind") != "find" and r["source"] not in ALWAYS, digest(r["url"]))):
            count[r["label"]] += 1
            most = 10**6 if r["label"] in SPECIES and scarce(r["label"]) else 60 if scarce(r["label"]) else 36
            if count[r["label"]] <= most:
                some.append(r)
        keep = some
        keep.sort(key=lambda r: (not scarce(r["label"]), r["label"], r["list"], r["source"], r.get("skull") or r.get("record") or "", digest(r["url"])))
        for r in keep:
            r["words"], r["name"] = f"{r['label'].split()[0][:3]}.{r['label'].split()[-1][:7]} {r['source'][:9]} {r['view'][0]}", r["file"]
        print(len(keep), Counter(r["label"] for r in keep if scarce(r["label"])).most_common(60))
        print(Counter(r["label"] for r in keep if not scarce(r["label"])).most_common(40))
        print(Counter(r["source"] for r in keep).most_common(20))
        write(sys.argv[2], keep, ["name", "words", "id", "label", "source", "view", "chance"])
    if sys.argv[1] == "portals":
        seen = {r["name"] for p in OUT.glob("upload/review*/review*.csv") if p.stem != sys.argv[2] for r in csv.DictReader(p.open())}
        rivals = ("Mustela lutreola", "Canis lupus", "Capra hircus", "Dama dama", "Lepus timidus")
        some = [r for r in some if r["file"] not in seen and r["list"] == "pictures" and r["label"] in (*SPECIES, *rivals)]
        keep, count = [], Counter()
        for r in sorted(some, key=lambda r: -r["chance"]):
            find = r["kind"] == "find"
            least = (0.1 if scarce(r["label"]) else 0.3) if find else 0.3
            most = 60 if find or scarce(r["label"]) else 8 if r["label"] in ("Canis lupus", "Vulpes vulpes") else 24
            if r["source"].startswith("Cowan") and r["label"] == "Mustela erminea":
                continue  # American ermines, of which E016 took enough
            key = r["label"], "find" if find else r["source"]
            if r["chance"] >= least and count[key] < most:
                count[key] += 1
                keep.append(r)
        keep.sort(key=lambda r: (r["kind"], not scarce(r["label"]), r["label"], r["source"], r["record"], r["url"]))
        for r in keep:
            r["words"], r["name"] = f"{r['label'].split()[0][:3]}.{r['label'].split()[-1][:7]} {r['source'][:9]} {r['view'][0]}", r["file"]
        print(len(keep), Counter((r["kind"], r["label"]) for r in keep).most_common(80))
        write(sys.argv[2], keep, ["name", "words", "id", "label", "source", "view", "chance"])
