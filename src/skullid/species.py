"""Names and families of the species the identifier can answer with, and close outsiders."""

# Scientific name, English name, family in plain words.
SPECIES = {
    "Canis familiaris": ("dog", "dogs"),
    "Capreolus capreolus": ("roe deer", "deer"),
    "Castor fiber": ("Eurasian beaver", "beavers"),
    "Cervus elaphus": ("red deer", "deer"),
    "Erinaceus europaeus": ("hedgehog", "hedgehogs"),
    "Felis catus": ("cat", "cats"),
    "Halichoerus grypus": ("grey seal", "seals"),
    "Lepus europaeus": ("brown hare", "hares and rabbits"),
    "Lutra lutra": ("otter", "mustelids"),
    "Martes foina": ("stone marten", "mustelids"),
    "Martes martes": ("pine marten", "mustelids"),
    "Meles meles": ("badger", "mustelids"),
    "Mustela erminea": ("stoat", "mustelids"),
    "Mustela nivalis": ("least weasel", "mustelids"),
    "Mustela putorius": ("polecat", "mustelids"),
    "Myotis mystacinus": ("whiskered bat", "bats"),
    "Neogale vison": ("American mink", "mustelids"),
    "Nyctereutes procyonoides": ("raccoon dog", "dogs"),
    "Ondatra zibethicus": ("muskrat", "voles"),
    "Oryctolagus cuniculus": ("rabbit", "hares and rabbits"),
    "Ovis aries": ("sheep", "cattle, sheep and goats"),
    "Phoca vitulina": ("harbour seal", "seals"),
    "Pipistrellus pipistrellus": ("common pipistrelle", "bats"),
    "Plecotus auritus": ("brown long-eared bat", "bats"),
    "Rattus norvegicus": ("brown rat", "rats and mice"),
    "Sciurus carolinensis": ("grey squirrel", "squirrels"),
    "Sciurus vulgaris": ("red squirrel", "squirrels"),
    "Sus scrofa": ("wild boar", "pigs"),
    "Talpa europaea": ("mole", "moles"),
    "Vulpes vulpes": ("red fox", "dogs"),
}


def common(name):
    return SPECIES[name][0]


def family(name):
    return SPECIES[name][1]
