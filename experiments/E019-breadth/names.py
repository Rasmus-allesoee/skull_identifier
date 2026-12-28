"""Write src/skullid/world.csv, the names the tool can give when it knows the place. One line per name the models learned.

name is what the model file says, species the name of today in the Mammal Diversity Database, so that two old names of one animal add up. Fossils stay out.
Run with PYTHONPATH=src .venv/bin/python experiments/E019-breadth/names.py
"""

import csv
import json
from collections import Counter
from pathlib import Path

from skullid.species import SPECIES

FOSSIL = {"Aenocyon dirus", "Coelodonta antiquitatis", "Smilodon fatalis", "Ursus spelaeus"}
# Names that neither the database nor GBIF leads to the right animal. species, English name
TODAY = {
    "Hipposideros vittatus": ("Macronycteris vittata", ""),
    "Mimon crenulatum": ("Gardnerycteris crenulata", ""),
    "Cebus imitator": ("Cebus imitator", "Panamanian white-faced capuchin"),
    "Ctenomys minutus": ("Ctenomys minutus", "tiny tuco-tuco"),
    "Handleyomys melanotis": ("Handleyomys melanotis", "black-eared rice rat"),
    "Lissonycteris angolensis": ("Myonycteris angolensis", ""),
    "Nyctimene albiventer": ("Nyctimene albiventer", "common tube-nosed bat"),
    "Pipistrellus ceylonicus": ("Pipistrellus ceylonicus", "Kelaart's pipistrelle"),
    "Pipistrellus stenopterus": ("Pipistrellus stenopterus", "narrow-winged pipistrelle"),
    "Tadarida aegyptiaca": ("Tadarida aegyptiaca", "Egyptian free-tailed bat"),
}
PLAIN = {
    "Antilocapridae": "pronghorns", "Balaenidae": "right whales", "Bovidae": "cattle, antelopes, sheep and goats", "Camelidae": "camels and llamas",
    "Canidae": "dogs", "Castoridae": "beavers", "Caviidae": "cavies", "Cercopithecidae": "Old World monkeys", "Cervidae": "deer", "Cricetidae": "voles, lemmings and New World mice",
    "Dasypodidae": "long-nosed armadillos", "Dasyuridae": "marsupial mice and quolls", "Delphinidae": "dolphins", "Didelphidae": "opossums", "Equidae": "horses", "Erethizontidae": "New World porcupines",
    "Erinaceidae": "hedgehogs", "Felidae": "cats", "Geomyidae": "pocket gophers", "Heteromyidae": "kangaroo rats", "Hyaenidae": "hyenas", "Hystricidae": "Old World porcupines",
    "Leporidae": "hares and rabbits", "Macropodidae": "kangaroos and wallabies", "Mephitidae": "skunks", "Molossidae": "free-tailed bats", "Muridae": "rats and mice", "Mustelidae": "mustelids",
    "Otariidae": "sea lions and fur seals", "Peramelidae": "bandicoots", "Phalangeridae": "brushtail possums", "Phocidae": "seals", "Phocoenidae": "porpoises", "Phyllostomidae": "leaf-nosed bats",
    "Procyonidae": "raccoons and coatis", "Pseudocheiridae": "ringtail possums", "Pteropodidae": "fruit bats", "Rhinolophidae": "horseshoe bats", "Sciuridae": "squirrels", "Soricidae": "shrews", "Suidae": "pigs",
    "Talpidae": "moles", "Tayassuidae": "peccaries", "Ursidae": "bears", "Vespertilionidae": "evening bats", "Viverridae": "civets and genets", "Vombatidae": "wombats", "Gliridae": "dormice",
    "Hominidae": "great apes", "Myocastoridae": "coypus", "Echimyidae": "spiny rats and coypu", "Ziphiidae": "beaked whales", "Herpestidae": "mongooses", "Hipposideridae": "roundleaf bats", "Phascolarctidae": "koalas", "Emballonuridae": "sheath-tailed bats", "Potoroidae": "bettongs and potoroos",
    "Bathyergidae": "mole-rats", "Atelidae": "howler and spider monkeys", "Rhinocerotidae": "rhinoceroses", "Procaviidae": "hyraxes", "Balaenopteridae": "rorquals",
}  # fmt: skip


PROPER = set(
    """Aardvark African Alaska Amazonian American Andean Angolan Antarctic Antillean Apennine Aquitanian Arabian Asian Australian Aztec Bactrian Baturité Benito Biak Bokhara Brazilian
    California Californian Canadian Cape Caspian Caucasian Central Chacma Chacoan Chilean Chinese Corsican Cuban Damara East Ecuadorian Egyptian England Ethiopian Etruscan Eurasian European Fijian
    Formosan Galapagos Gambian Guadalupe Guayaquil Guianan Guinea Himalayan Iberian Indian Indo Indochinese Ipanema Italian Japanese Javan Joaquin Karoo Madagascan Madura Malayan Manchurian
    Marianas Mauritian Mediterranean Mexican Mongolian Natal Nepal Nepalese New Nigerian North Pacific Panamanian Papuan Paraguayan Persian Philippine San Siberian Somali Steller Sulawesi
    Sumatran Sunda Sunda Suni Taiwanese Tasmanian Timor Toltec Trinidad Trinidadian Vancouver Virginia Yucatan Zealand Zhejiang""".split()
) - {"Aardvark", "Central", "Suni", "North"}


def worded(english):
    """The database writes every word large. Only names of places and people keep that."""
    words = []
    for word in english.split():
        parts = [
            x if x in PROPER or x.endswith("'s") or not x[:1].isupper() else x.lower()
            for x in word.split("-")
        ]
        words.append("-".join(parts))
    return " ".join(words)


def main():
    known = {
        r["sciName"].replace("_", " "): r
        for r in csv.DictReader(open("scratch/E019/data/mdd.csv"))
    }
    endings = {}
    for k, r in known.items():
        endings.setdefault((r["family"].capitalize(), k.split()[1][:-2]), []).append(k)
    gbif = json.loads(Path("runs/E019/place/names.json").read_text())
    out = []
    for name in sorted(gbif):
        if name in FOSSIL or known.get(name, {}).get("extinct") == "1":
            print("left out", name)
            continue
        species, english = TODAY.get(name, (None, ""))
        if species is None:
            also = gbif[name]["species"]
            options = [k for k in (name, also) if k in known]
            for old in (name, also or name):
                options += endings.get((gbif[name]["family"], old.split()[1][:-2]), [])
            species = options[0]
        row = known.get(species)
        family = (row["family"] if row else gbif[name]["family"]).capitalize()
        english = worded(english or row["mainCommonName"])
        if name in SPECIES:  # the northern animals keep the words they have
            english, species = SPECIES[name][0], name
        out.append(
            dict(name=name, species=species, english=english, family=PLAIN.get(family, family))
        )
    with open("src/skullid/world.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(out)
    print(
        len(out),
        "names,",
        len({r["species"] for r in out}),
        "species",
        Counter(r["family"] for r in out).most_common(12),
    )
    print("no English name", [r["name"] for r in out if not r["english"]])
    print(
        "joined",
        [
            (k, [r["name"] for r in out if r["species"] == k])
            for k, n in Counter(r["species"] for r in out).items()
            if n > 1
        ],
    )


if __name__ == "__main__":
    main()
