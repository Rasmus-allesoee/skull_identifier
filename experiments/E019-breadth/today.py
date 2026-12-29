"""The species of today behind an old name or behind the number of a type specimen, from the Mammal Diversity Database v2.5.

species(name) is one of its 6,904 species or "". kept_as(museum, number) is the species that a type specimen belongs to today, or "".
Its table of 66,616 names holds every combination in use, so nothing has to be guessed from the ending of a name. Both files come from
https://github.com/mammaldiversity/mammaldiversity.github.io, MDD.zip, and stay in scratch/E019/data.
today.py checks the names that the shipped tool gives.
"""

import csv
import re
from collections import Counter, defaultdict
from functools import cache

HOME = "scratch/E019/data/"
WRONG = re.compile(r"misidentification|incertae|nomen_nudum")


@cache
def valid():
    with open(HOME + "mdd.csv", newline="") as f:
        return {r["sciName"].replace("_", " "): r for r in csv.DictReader(f)}


@cache
def tables():
    names, types = defaultdict(Counter), {}
    with open(HOME + "mdd-synonyms.csv", newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r["MDD_species"] not in valid():
                continue
            for n in {r["MDD_original_combination"], r["MDD_normalized_original_combination"]}:
                plain = re.sub(r"\s*\([^)]*\)", "", n).strip()
                if not WRONG.search(r["MDD_nomenclature_status"]):
                    # The name as first given weighs more than a later use of it for another animal
                    names[plain][r["MDD_species"]] += 10 if "available" in r["MDD_nomenclature_status"] else 1
            for museum, number in re.findall(r"([A-Z]+)(?::Mamm(?:als)?:|:MAMM:|[: ])\D{0,3}(\d+)", r["MDD_holotype"], re.I):
                types.setdefault((museum.upper(), number.lstrip("0")), r["MDD_species"])
    return names, types


def species(name):
    words = str(name).split()
    for n in (" ".join(words), " ".join(words[:2])):
        if n in valid():
            return n
        some = tables()[0].get(n)
        if some:
            first, *rest = some.most_common(2)
            if not rest or first[1] > rest[0][1]:
                return first[0]
    return ""


def kept_as(museum, number):
    found = re.search(r"\d+", str(number or ""))
    return tables()[1].get((museum.upper(), found[0].lstrip("0")), "") if found else ""


if __name__ == "__main__":
    rows = list(csv.DictReader(open("src/skullid/world.csv")))
    other = [(r["name"], r["species"], species(r["name"])) for r in rows if species(r["name"]) != r["species"]]
    print(len(rows), "names of the tool,", len(other), "where the database says something else")
    for r in other:
        print("  ", *r, sep=" | ")
