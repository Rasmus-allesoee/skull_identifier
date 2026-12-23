"""Names and families of the species the identifier can answer with, and close outsiders."""

# Scientific name, English name, family in plain words.
SPECIES = {
    "Alces alces": ("moose", "deer"),
    "Bos taurus": ("cattle", "cattle, sheep and goats"),
    "Canis familiaris": ("dog", "dogs"),
    "Capreolus capreolus": ("roe deer", "deer"),
    "Castor fiber": ("Eurasian beaver", "beavers"),
    "Cervus elaphus": ("red deer", "deer"),
    "Equus caballus": ("horse", "horses"),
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


# Typical adult skull length in mm, rounded from general knowledge and not from a cited
# source. Only a loose guide where no skull was measured, hence the wide spread beside it.
TYPICAL = {
    "Alces alces": (560, 0.12),
    "Bos taurus": (480, 0.15),
    "Canis familiaris": (190, 0.30),
    "Capreolus capreolus": (195, 0.10),
    "Castor fiber": (140, 0.12),
    "Cervus elaphus": (360, 0.15),
    "Equus caballus": (540, 0.18),
    "Felis catus": (92, 0.10),
    "Halichoerus grypus": (240, 0.20),
    "Lepus europaeus": (98, 0.10),
    "Lutra lutra": (112, 0.10),
    "Meles meles": (130, 0.10),
    "Nyctereutes procyonoides": (120, 0.10),
    "Ondatra zibethicus": (65, 0.10),
    "Oryctolagus cuniculus": (77, 0.12),
    "Ovis aries": (255, 0.15),
    "Phoca vitulina": (195, 0.20),
    "Rattus norvegicus": (45, 0.15),
    "Sus scrofa": (340, 0.20),
}
