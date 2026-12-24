"""Pack the confirmed model for skullid, then name the owner's skulls with it and with the E016 model.

ship17.py pack | own. Lengths per species are those of E016. The encoder must lie in runs/weights and be pinned in skullid.encoders.
"""

import json
import sys
from pathlib import Path

from confirm17 import FROZEN, SHIPPED
from final17 import outside, ready

from skullbench import own
from skullbench.common import digest, write
from skullid.identify import Identifier, load, save
from skullid.species import SPECIES

NEW = Path("runs/models/north-33-tuned.npz")
ENCODER = "bioclip25-skulls"


def pack():
    frozen, (_, old) = json.loads(FROZEN.read_text())["E017"], load(SHIPPED)
    model = ready(frozen["folder"], frozen["vectors"], "full")
    if set(model["names"].tolist()) - set(outside(model)) != set(SPECIES):
        raise ValueError("The list of names differs from the shipped one")
    how = {k: frozen[k] for k in ("sharpness", "agreement", "margin")}
    how |= dict(threshold=-9.0, refusal="similarity", close=True, outside=outside(model), lengths=old["lengths"])
    save(NEW, model, ENCODER, **how)
    print(NEW, digest(NEW.read_bytes()), NEW.stat().st_size)


def test():
    table = []
    for arm, path in (("E016", SHIPPED), ("E017", NEW)):
        identifier = Identifier(path)
        table += own.score(arm, identifier.fitted, identifier.settings, own.vectors(identifier))
    print(*own.told(table), sep="\n")
    write("results/E017/own.csv", table)


if __name__ == "__main__":
    dict(pack=pack, own=test)[sys.argv[1]]()
