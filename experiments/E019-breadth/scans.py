"""List 3D skulls that may be fetched without a login, for kaggle/shoot.py.

scans.py smithsonian ROWS   reads the records of the Smithsonian's open 3D scans and writes results/E019/scans.csv
ROWS is the table of huggingface.co/datasets/hugging-3d/smithsonian-open-access-3d without its pictures. All of it is CC0.
Only skulls of living mammals that are named to the species, and no people.
"""

import ast
import csv
import json
import sys
from collections import Counter

FIELDS = [
    "uid",
    "species",
    "who",
    "part",
    "source",
    "licence",
    "millimetres",
    "megabytes",
    "url",
]
EXTINCT = {
    "Archaeotherium",
    "Bison latifrons",
    "Chonecetus",
    "Isthminia",
    "Leptophoca",
    "Merycoidodon",
}
# Names that the list of the tool writes in another way
SAME = {
    "Bunopithecus hoolock": "Hoolock hoolock",
    "Nasalis concolor": "Simias concolor",
    "Presbytis cristata": "Trachypithecus cristatus",
    "Symphalangus klossii": "Hylobates klossii",
}


def smithsonian(path):
    for x in json.load(open(path)):
        title = (x["package_title"] or "").lower()
        if x["unit_code"] != "NMNHMAMMALS" and "Mammalia" not in str(x["tax_class"]):
            continue
        if "cranium" not in title and "skull" not in title:
            continue
        file = x["mesh_url"].split("/")[-1].lower()
        if "mandible" in file and "cranium" not in file:  # a deer that is only its lower jaw
            continue
        said = (
            ast.literal_eval(x["scientific_name"])
            if isinstance(x["scientific_name"], str)
            else x["scientific_name"]
        )
        words = (said or [x["title"]])[0].replace("cf.", "").split()
        species = " ".join(words[:2])
        species = SAME.get(species, species)
        if (
            len(words) < 2
            or words[1] in ("sp", "sp.")
            or {species, words[0]} & EXTINCT
            or species == "Homo sapiens"
        ):
            continue
        size = json.loads(x["stats_json"])["bbox_extents"]
        scale = 1000 if max(size) < 3 else 1  # some files count in metres
        yield dict(
            uid=x["package_id"], species=species, who=x["record_id"], part="with jaw" if "mandible" in title else "cranium",
            source="Smithsonian", licence="CC0", millimetres=" ".join(f"{v * scale:.0f}" for v in sorted(size, reverse=True)),
            megabytes=round(int(x["size_bytes"]) / 1e6, 1), url=x["mesh_url"],
        )  # fmt: skip


if __name__ == "__main__":
    rows = sorted(
        dict(smithsonian=smithsonian)[sys.argv[1]](sys.argv[2]),
        key=lambda r: (r["species"], r["who"]),
    )
    with open("results/E019/scans.csv", "w", newline="") as f:
        w = csv.DictWriter(f, FIELDS, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(
        len(rows),
        "skulls of",
        len({r["species"] for r in rows}),
        "species",
        Counter(r["part"] for r in rows),
        round(sum(r["megabytes"] for r in rows) / 1000, 1),
        "GB",
    )
