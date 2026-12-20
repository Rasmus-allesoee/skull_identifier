"""Summarize Alhajeri's public workbook by museum and voucher, without acquiring images."""

import hashlib
import json
import subprocess
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from pathlib import Path

URL = "https://docs.google.com/spreadsheets/d/1Q--zsAFxt7t9s7KlfvQsOdmA5mu765J6/export?format=xlsx"


def main():
    book = Path("data/raw/rodents.xlsx")
    book.parent.mkdir(parents=True, exist_ok=True)
    if not book.exists():
        raw = subprocess.check_output(
            ["curl", "-fsSL", "--max-filesize", "5000000", "--max-time", "60", URL]
        )
        if not raw.startswith(b"PK"):
            raise ValueError("Check catalogue access")
        book.write_bytes(raw)
    with zipfile.ZipFile(book) as z:
        strings = ["".join(x.itertext()) for x in ET.fromstring(z.read("xl/sharedStrings.xml"))]
        rows = ET.fromstring(z.read("xl/worksheets/sheet1.xml")).findall(".//{*}row")
    groups = defaultdict(set)
    for i, row in enumerate(rows):
        fields = {}
        for c in row:
            v = c.findtext("{*}v")
            if v:
                fields[c.get("r").rstrip("0123456789")] = (
                    strings[int(v)] if c.get("t") == "s" else v
                )
        name, source, key = (fields[k] for k in ("C", "D", "E"))
        if i == 0:
            if (name, source, key) != ("Taxon / OTU", "Museum", "Voucher"):
                raise ValueError("Changed workbook")
        elif not name.endswith(" sp."):
            groups[name].add((source, key))
    result = dict(
        rows=len(rows) - 1,
        labels=len(groups),
        named=sum(map(len, groups.values())),
        depth={n: sum(len(g) >= n for g in groups.values()) for n in (5, 10, 20, 50)},
        multi20=sum(len(g) >= 20 and len({m for m, _ in g}) >= 2 for g in groups.values()),
    )
    Path("runs").mkdir(exist_ok=True)
    Path("runs/rodents.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result, hashlib.sha256(book.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
