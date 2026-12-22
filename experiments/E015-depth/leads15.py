"""Every lead iNaturalist has for the thirty labels, and for many species off the list.

leads15.py bones|words|scan|outside [A/B] fetches metadata pages. Without arguments it counts.
bones: records marked as bone, in the bone project or with "skull" in the text.
words: the word for skull in other European languages, all labels at once.
scan: records of scarce species that nobody marked as a living animal.
outside: records marked as bone for species that stay off the list.
"""

import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skullaudit.finds import BONE, DEAD, EUROPE, in_europe, label_of, search

ROOT = Path("data/raw/e015/inat")
LATE = "2024-05-01"  # BioCLIP 2 cannot have trained on uploads after April 2024
TAXA = {
    "Vulpes vulpes": 42069,
    "Martes foina": 41800,
    "Martes martes": 41796,
    "Mustela nivalis": 569428,
    "Sciurus vulgaris": 46001,
    "Myotis mystacinus": 40314,
    "Pipistrellus pipistrellus": 40364,
    "Plecotus auritus": 40416,
    "Meles meles": 855297,
    "Mustela erminea": 41808,
    "Mustela putorius": 41812,
    "Neogale vison": 1264432,
    "Lutra lutra": 41850,
    "Erinaceus europaeus": 43042,
    "Talpa europaea": 46970,
    "Lepus europaeus": 43128,
    "Oryctolagus cuniculus": 43151,
    "Capreolus capreolus": 42184,
    "Cervus elaphus": 204113,
    "Sus scrofa": 42134,
    "Ovis aries": 121578,
    "Felis catus": 118552,
    "Canis familiaris": 47144,
    "Nyctereutes procyonoides": 855311,
    "Phoca vitulina": 41708,
    "Halichoerus grypus": 41733,
    "Sciurus carolinensis": 46017,
    "Rattus norvegicus": 44576,
    "Ondatra zibethicus": 45763,
    "Castor fiber": 43793,
}
# Common finds where Europe alone has more than enough. Boars elsewhere are often feral pigs.
EUROPE_ONLY = ("Sus scrofa", "Capreolus capreolus", "Cervus elaphus")
ROUTES = dict(bone=BONE, project=dict(project_id=488), text=dict(q="skull"))
WORDS = dict(
    dutch="schedel", german="Schädel", french="crâne", spanish="cráneo", italian="cranio",
    russian="череп", polish="czaszka", czech="lebka", danish="kranie", swedish="kranium",
    finnish="kallo", hungarian="koponya", portuguese="crânio", latin="cranium", german2="Schaedel",
)
SCARCE = (
    "Mustela erminea", "Mustela putorius", "Mustela nivalis", "Martes martes", "Martes foina",
    "Nyctereutes procyonoides", "Neogale vison", "Lutra lutra", "Talpa europaea",
)
# Living animals are marked as an organism (24), so the rest may hold unmarked bones.
SCAN = dict(unmarked=dict(without_term_id=22), dead=DEAD | dict(without_term_value_id=24))
DEEP = 8  # pages of 200 per route
# Species off the list. The first group teaches what another mammal looks like. The second
# never does and only appears in the confirmation, so it shows what happens with the unknown.
TEACH = """Alces alces|Dama dama|Muntiacus reevesi|Bos taurus|Capra hircus|Equus caballus|Procyon lotor
Myocastor coypus|Rattus rattus|Odocoileus virginianus|Odocoileus hemionus|Cervus canadensis
Didelphis virginiana|Mephitis mephitis|Canis latrans|Lynx rufus|Marmota monax|Erethizon dorsatum
Sylvilagus floridanus|Lepus californicus|Dasypus mexicanus|Zalophus californianus|Arctocephalus pusillus
Macropus giganteus|Pecari tajacu|Ovis canadensis|Lontra canadensis|Sciurus niger|Microtus arvalis
Microtus agrestis|Delphinus delphis|Megascapheus bottae|Phacochoerus africanus|Hystrix cristata
Vombatus ursinus|Lama guanicoe|Tamiasciurus hudsonicus|Mus musculus|Papio ursinus"""
UNTAUGHT = """Rangifer tarandus|Rupicapra rupicapra|Phocoena phocoena|Pusa hispida|Capra ibex|Saiga tatarica
Urocyon cinereoargenteus|Ursus americanus|Taxidea taxus|Trichosurus vulpecula|Aplodontia rufa|Enhydra lutris
Puma concolor|Antilocapra americana|Arvicola amphibius|Procavia capensis|Nasua narica|Hydrochoerus hydrochaeris
Glis glis|Otospermophilus beecheyi|Phascolarctos cinereus|Wallabia bicolor|Lepus timidus|Canis lupus|Canis aureus"""
TEACH, UNTAUGHT = (tuple(re.split(r"[|\n]", x)) for x in (TEACH, UNTAUGHT))


def outside():
    """Taxon numbers of the species off the list, from iNaturalist's own counts."""
    ids = {}
    for area in ("world", "europe"):
        found = json.loads((ROOT.parent / f"species-{area}.json").read_text())["results"]
        ids |= {r["taxon"]["name"]: r["taxon"]["id"] for r in found}
    return {k: ids[k] for k in TEACH + UNTAUGHT if k in ids}


def name(label, route):
    return f"{label.replace(' ', '-').lower()}-{route}"


def jobs(mode):
    """(cache name, query, pages) of one kind of search."""
    if mode == "bones":
        for label, taxon in TAXA.items():
            place = dict(place_id=EUROPE) if label in EUROPE_ONLY else {}
            for route, query in ROUTES.items():
                yield name(label, route), query | place | dict(taxon_id=taxon), DEEP
    elif mode == "words":
        listed = ",".join(map(str, TAXA.values()))
        for language, word in WORDS.items():
            yield f"words-{language}", dict(q=word, taxon_id=listed), 5
    elif mode == "scan":
        for label in SCARCE:
            for route, query in SCAN.items():
                query = query | dict(taxon_id=TAXA[label], place_id=EUROPE)
                yield name(label, route), query, 45
    elif mode == "outside":
        for label, taxon in outside().items():
            yield name(label, "bone"), BONE | dict(taxon_id=taxon), 1


def leads(modes=("bones", "words")):
    """Observations by label and id, each once."""
    taxa = outside() if modes == ("outside",) else TAXA
    found = {k: {} for k in taxa}
    for mode in modes:
        for cached, query, pages in jobs(mode):
            for r in search(ROOT, cached, query, pages)[0]:
                label = label_of(r, taxa)
                if label and r["photos"]:
                    found[label].setdefault(str(r["id"]), r)
    return found


if __name__ == "__main__":
    if len(sys.argv) > 1:
        part, parts = map(int, sys.argv[2].split("/")) if sys.argv[2:] else (0, 1)
        todo = list(jobs(sys.argv[1]))[part::parts]
        with ThreadPoolExecutor(2) as pool:
            work = lambda job: (job[0], *search(ROOT, *job, fetch=True))  # noqa: E731
            for cached, rows, total in pool.map(work, todo):
                print(cached, len(rows), "of", total, flush=True)
    else:
        found = leads()
        for label, mine in found.items():
            late = [r for r in mine.values() if r["created_at"] >= LATE]
            people = len({r["user"]["id"] for r in mine.values()})
            europe = sum(map(in_europe, mine.values()))
            print(f"{label:26}", len(mine), "europe", europe, "late", len(late), "people", people)
        print(Counter(r["quality_grade"] for m in found.values() for r in m.values()))
