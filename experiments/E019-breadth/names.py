"""Write src/skullid/world.csv, the names the tool can give when it knows the place. One line per name the models learned.

name is what the model file says, species the name of today in the Mammal Diversity Database, so that two old names of one animal add up. Fossils stay out.
Run with PYTHONPATH=src .local/museum/bin/python experiments/E019-breadth/names.py [NAMING_STEP.npz], and only names that this file knows are kept.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np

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
    "Rattus lutreolus": ("Rattus lutreola", ""),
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
    "Abrocomidae": "chinchilla rats", "Acrobatidae": "feather-tailed possums", "Anomaluridae": "scaly-tailed squirrels", "Aotidae": "night monkeys", "Aplodontiidae": "mountain beaver", "Bradypodidae": "three-toed sloths",
    "Burramyidae": "pygmy possums", "Caenolestidae": "shrew opossums", "Callitrichidae": "marmosets and tamarins", "Calomyscidae": "mouse-like hamsters", "Cebidae": "capuchins and squirrel monkeys", "Cetotheriidae": "pygmy right whale",
    "Cheirogaleidae": "dwarf and mouse lemurs", "Chinchillidae": "chinchillas and viscachas", "Chlamyphoridae": "fairy armadillos", "Choloepodidae": "two-toed sloths", "Chrysochloridae": "golden moles", "Ctenodactylidae": "gundis",
    "Ctenomyidae": "tuco-tucos", "Cuniculidae": "pacas", "Cyclopedidae": "silky anteaters", "Cynocephalidae": "colugos", "Dasyproctidae": "agoutis", "Daubentoniidae": "aye-aye", "Dipodidae": "jerboas", "Dugongidae": "dugong",
    "Elephantidae": "elephants", "Euphractidae": "hairy armadillos", "Eupleridae": "Malagasy carnivores", "Galagidae": "galagos", "Giraffidae": "giraffes and okapi", "Heterocephalidae": "naked mole-rat", "Hippopotamidae": "hippopotamuses",
    "Hylobatidae": "gibbons", "Hypsiprymnodontidae": "musky rat-kangaroo", "Indriidae": "indris and sifakas", "Iniidae": "Amazon river dolphins", "Kogiidae": "pygmy and dwarf sperm whales", "Lemuridae": "true lemurs", "Lepilemuridae": "sportive lemurs",
    "Lorisidae": "lorises and pottos", "Macroscelididae": "elephant shrews", "Manidae": "pangolins", "Megadermatidae": "false vampire bats", "Microbiotheriidae": "colocolos", "Miniopteridae": "bent-winged bats", "Monodontidae": "narwhal and beluga",
    "Mormoopidae": "mustached bats", "Moschidae": "musk deer", "Myrmecobiidae": "numbat", "Myrmecophagidae": "large anteaters", "Mystacinidae": "New Zealand short-tailed bats", "Nandiniidae": "African palm civet", "Natalidae": "funnel-eared bats",
    "Nesomyidae": "pouched rats and climbing mice", "Noctilionidae": "bulldog bats", "Notoryctidae": "marsupial moles", "Nycteridae": "slit-faced bats", "Ochotonidae": "pikas", "Octodontidae": "degus and relatives", "Odobenidae": "walrus",
    "Ornithorhynchidae": "platypus", "Orycteropodidae": "aardvark", "Pedetidae": "springhares", "Petauridae": "gliding possums", "Petromuridae": "dassie rat", "Physeteridae": "sperm whale", "Pitheciidae": "titis, sakis and uakaris",
    "Pontoporiidae": "franciscana", "Potamogalidae": "otter shrews", "Rhinonycteridae": "trident bats", "Rhinopomatidae": "mouse-tailed bats", "Sminthidae": "birch mice", "Solenodontidae": "solenodons", "Spalacidae": "blind mole-rats, zokors and bamboo rats",
    "Tachyglossidae": "echidnas", "Tapiridae": "tapirs", "Tarsiidae": "tarsiers", "Tarsipedidae": "honey possum", "Tenrecidae": "tenrecs", "Thryonomyidae": "cane rats", "Thylacomyidae": "bilbies", "Thyropteridae": "disk-winged bats",
    "Tolypeutidae": "three-banded and naked-tailed armadillos", "Tragulidae": "chevrotains", "Trichechidae": "manatees", "Tupaiidae": "treeshrews", "Zapodidae": "jumping mice",
}  # fmt: skip


PROPER = set(
    """Aardvark African Alaska Amazonian American Andean Angolan Antarctic Antillean Apennine Aquitanian Arabian Asian Australian Aztec Bactrian Baturité Benito Biak Bokhara Brazilian
    California Californian Canadian Cape Caspian Caucasian Central Chacma Chacoan Chilean Chinese Corsican Cuban Damara East Ecuadorian Egyptian England Ethiopian Etruscan Eurasian European Fijian
    Formosan Galapagos Gambian Guadalupe Guayaquil Guianan Guinea Himalayan Iberian Indian Indo Indochinese Ipanema Italian Jamaican Japanese Amur Choco Columbian Dinaric Dulzura Lusitanian Maule Neotropical Perla Queensland Wyoming Yuma Javan Joaquin Karoo Madagascan Madura Malayan Manchurian
    Marianas Mauritian Mediterranean Mexican Mongolian Natal Nepal Nepalese New Nigerian North Pacific Panamanian Papuan Paraguayan Persian Philippine San Sao São Lourenço Sechuran Siberian Somali Steller Sulawesi
    Sumatran Sunda Sunda Suni Taiwanese Tasmanian Timor Toltec Trinidad Trinidadian Vancouver Virginia Yucatan Zealand Zhejiang
    Aba Abo Angel Apo Dorado Guarda Lyell Negro Pirre Vacas Abyssinian Alabama Albertine Aldabra Altai Amazon Anamban Andaman Angoni Ankarafantsika Appalachian Arata Arizona Assamese Atacama Atlantic Bahamian Baja Bangka Banka Barbary Basilan Beira Bengal
    Beringian Bogotá Bolaños Bornean Boyaca Cambodian Caribbean Carmen Celebes Cerralvo Chiapan Chihuahuan Chuuk Coahuila Cofre Colombian Colorado Columbia Congo Cozumelan Curaçao Cyrenaica Darién Daurian Diego
    Dolores Dominica Dominican El Eldorado Elgon Eritrean Esteban Everglades Felipe Florida Gansu Gargues Geata Gorongosa Grande Guaira Guatemalan Guerrero Guyanan Hawaiian Hindu Hispaniolan Honduran Idaho Ilin
    Indomalayan Indonesian Inyo Isarog Jalisco Javanese Kalimantan Kashmir Kenya Kilimanjaro Kivu Korean Kush La Lagoa Lahontan Levantine Liberian Lindu Luzon Madagascar Madre Magdalena Maghreb Mahale Malagasy Malay
    Malaysian Malindang Marías Mentawai Miahuatlan Michoacan Mindanao Mindoro Mohave Moluccan Mongalla Mozambique Murree Nairobi Namib Nearctic Nicobar Nile Nilgiri Nubian Nyika Oaxacan Okinawa Olympic Oregon Orizaba
    Owyhee Pagai Palawan Panama Panamint Paraguana Patagonian Paulo Peleng Pemba Perote Peruvian Piute Popocatepetl Pribilof Puebla Puerto Punta Rican Rio Russian Ruwenzori Rwenzori Saharan Samoan Santa Santarém
    Sardinian Selayar Serengeti Seychelles Siberut Sicilian Sierra Simalur Sinaloan Siskiyou Somalian Sonoma Sonoran Suriname Taita Talamancan Tamaulipas Tana Tanzania Tanzanian Tatra Tehuantepec Temboan Texas
    Tibetan Torresian Totontepec Tres Tumbala Udzungwa Ugandan Uinta Umboi Unalaska Unduavi Usambara Valdivian Veracruz Victoria Voi Washington Yankari Yucatán Yungas Zacatecan Zacatecas Zamora Zempoaltepec""".split()
) - {"Aardvark", "Central", "Suni", "North"}


def worded(english):
    """The database writes every word large. Only names of places and people keep that."""
    words = []
    for word in english.split():
        parts = [
            x if x in PROPER or x.endswith(("'s", "'")) or not x[:1].isupper() else x.lower()
            for x in word.replace("’", "'").split("-")
        ]
        words.append("-".join(parts))
    said = " ".join(words)
    for half in (
        "south",
        "north",
        "west",
        "east",
        "central",
    ):  # the south of a continent, not a southern animal
        said = re.sub(rf"\b{half} (?=African|American|Asian)", half.capitalize() + " ", said)
    said = re.sub(r"\b(mount|lord) (?=[A-Z])", lambda m: m[0].capitalize(), said)
    return said.replace("rocky mountain", "Rocky Mountain")


def main(model=None):
    known = {
        r["sciName"].replace("_", " "): r
        for r in csv.DictReader(open("scratch/E019/data/mdd.csv"))
    }
    endings = {}
    for k, r in known.items():
        endings.setdefault((r["family"].capitalize(), k.split()[1][:-2]), []).append(k)
    gbif = json.loads(Path("runs/E019/place/names.json").read_text())
    out, learned = [], None
    if model:
        with np.load(model, allow_pickle=False) as z:
            learned = {str(k) for k in z["names"]}
        print("learned, but without a map", sorted(learned - set(gbif) - FOSSIL))
    for name in sorted(gbif):
        if learned is not None and name not in learned:
            print("not learned", name)
            continue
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
    main(*sys.argv[1:])
