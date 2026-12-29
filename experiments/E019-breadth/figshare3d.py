"""Collections of 3D skulls that research papers left on Figshare, and one spelling of names for the scans of every source.

figshare3d.py list     what each archive holds, one line per skull, results/E019/figshare3d.csv
figshare3d.py names    what the tool calls each scanned species, results/E019/scan-names.csv
Figshare's interface is open to programs. An archive is read from afar, so nothing big is fetched here. kaggle/unpack.py fetches the skulls.
Run with PYTHONPATH=src .local/museum/bin/python
"""

import csv
import hashlib
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

from today import species, valid

OUT = Path("results/E019")
AGENT = {"User-Agent": "skull-identifier-research/0.1 (open-source hobby research)"}
FILES = "https://ndownloader.figshare.com/files/"
# article, what it is, licence, and the archive when there is one
SETS = {
    "bovids": (26861932, "Bibi and Tyler, evolution of the bovid cranium", "CC BY-SA", 48852310),
    "primates": (5971231, "Griffin, macroevolution of primate skull shape", "CC BY 4.0", 10708834),
    "squirrels": (24981558, "Chandler and others, red squirrels of Great Britain", "CC BY 4.0", 43995867),
    "marsupials": (20459793, "Weisbecker and others, basicranium of marsupials", "CC BY-NC", None),
}  # fmt: skip
# Fossils, casts, people, skulls without their horns, a skull without a species, and an extinct animal
OUTSIDE = r"primigenius|cast|no horns|Madoqua sp |Homo_sapiens|Thylacinus"


# Written otherwise in the file, or an old name that a machine leads to the wrong animal
MEANT = {
    "Capra hircus aegagrus": "Capra aegagrus",
    "Capra ibex sibirica": "Capra sibirica",
    "Cephalophus niger (maxwelli)": "Philantomba maxwellii",
}
TODAY = {
    "Neotragus moschatus": "Nesotragus moschatus",
    "Elaphodus michanus": "Elaphodus cephalophus",
    "Antechinus melanurus": "Murexia melanura",
    "Pygathrix sanctorum": "Trachypithecus obscurus",  # the langur of St Matthew Island, by its name of 1910
    "Sus domesticus": "Sus scrofa",
    # Slips of the pen, read by eye
    "Daubentonia madagascarensis": "Daubentonia madagascariensis",
    "Gracilanus agilis": "Gracilinanus agilis",
    "Lutriolina crassicaudatus": "Lutreolina crassicaudata",
    "Naemorahedus sumatraensis": "Capricornis sumatraensis",
    "Naemorhaedus goral": "Naemorhedus goral",
    "Nanger soemmeringi": "Nanger soemmerringii",
    "Pygathrix nigriceps": "Pygathrix nigripes",
    "Rhyncolestes raphanurus": "Rhyncholestes raphanurus",
    "Saiga tatarcia": "Saiga tatarica",
    "Neotragus kirki": "Madoqua kirkii",
}


class Far(io.RawIOBase):
    """A file on a server, read in pieces."""

    def __init__(self, url):
        ask = urllib.request.Request(url, headers=AGENT | {"Range": "bytes=0-0"})
        with urllib.request.urlopen(ask, timeout=60) as r:
            self.url, self.size = r.geturl(), int(r.headers["Content-Range"].split("/")[1])
        self.at = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.at

    def seek(self, to, whence=0):
        self.at = to + (0, self.at, self.size)[whence]
        return self.at

    def readinto(self, held):
        last = min(self.at + len(held), self.size) - 1
        if last < self.at:
            return 0
        ask = urllib.request.Request(self.url, headers=AGENT | {"Range": f"bytes={self.at}-{last}"})
        with urllib.request.urlopen(ask, timeout=120) as r:
            data = r.read()
        held[: len(data)] = data
        self.at += len(data)
        return len(data)


def listed():
    rows = []
    for kind, (article, about, licence, archive) in SETS.items():
        if archive:
            z = zipfile.ZipFile(io.BufferedReader(Far(f"{FILES}{archive}"), 1 << 16))
            files = [(x.filename, x.file_size, f"{FILES}{archive}") for x in z.infolist()]
        else:
            ask = urllib.request.Request(
                f"https://api.figshare.com/v2/articles/{article}", headers=AGENT
            )
            with urllib.request.urlopen(ask, timeout=60) as r:
                files = [(f["name"], f["size"], f["download_url"]) for f in json.load(r)["files"]]
        for path, size, url in files:
            stem = Path(path).stem
            if not re.search(r"\.(ply|stl)$", path, re.I) or "__MACOSX" in path:
                continue
            if re.search(OUTSIDE, stem):
                print("left out", stem)
                continue
            words = re.split(r"[ _]+", stem)
            species = (
                "Sciurus vulgaris" if kind == "squirrels" else " ".join(words[:2]).capitalize()
            )
            species = next((v for k, v in MEANT.items() if stem.startswith(k)), species)
            uid = "fig-" + hashlib.sha256(f"{article}/{path}".encode()).hexdigest()[:16]
            rows.append(dict(uid=uid, given=species, who=uid, set=kind, specimen=" ".join(words[2:] if kind != "squirrels" else words),
                             megabytes=round(size / 1e6, 1), licence=licence, about=about, file=path, url=url))  # fmt: skip
        time.sleep(1)
    with open(OUT / "figshare3d.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        len(rows),
        "skulls,",
        len({r["given"] for r in rows}),
        "names",
        Counter(r["set"] for r in rows),
    )


def read(path):
    return list(csv.DictReader(open(path)))


def matched(given):
    """The tool's own name for each given one, by way of its species of today. given counts skulls by name."""
    tool, own = {}, {}
    for r in read("src/skullid/world.csv"):
        tool.setdefault(r["species"], []).append(r["name"])
        tool.setdefault(species(r["species"]), []).append(r["name"])
        own[r["name"]] = r["species"]
    rows = []
    for name in sorted(given):
        if name in TODAY:
            today, way = TODAY[name], "by hand"
        elif name in own:
            today, way = own[name], "the tool"
        else:
            today = species(name)
            way = "database" if today else "nothing"
        name_of = tool.get(today, []) if today else []
        ours = name if name in own else name_of[0] if name_of else ""
        rows.append(dict(given=name, skulls=given[name], today=today, tool=ours, label=ours or today, family=valid().get(today, {}).get("family", "").capitalize(), way=way))  # fmt: skip
    return rows


def names():
    given = Counter(r["species"] for r in read(OUT / "scans.csv"))
    given += Counter(
        r["species"] for r in read(OUT / "models3d-look.csv") if r["verdict"] == "good"
    )
    given += Counter(r["given"] for r in read(OUT / "figshare3d.csv"))
    rows = matched(given)
    with open(OUT / "scan-names.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        len(rows),
        "names,",
        sum(bool(r["tool"]) for r in rows),
        "known to the tool,",
        len({r["label"] for r in rows if not r["tool"]}),
        "new",
    )
    for r in rows:
        if r["given"] != r["label"] or not r["today"]:
            print("  ", r["given"], "->", r["today"], "| tool:", r["tool"], "|", r["way"])


if __name__ == "__main__":
    dict(list=listed, names=names)[sys.argv[1]]()
