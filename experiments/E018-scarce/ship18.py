"""Pack what E018 froze for skullid, then name the owner's skulls with it, beside the answers that E017 gave.

ship18.py pack | own. Lengths per species are those of E017. Each encoder must lie in runs/weights and be pinned in skullid.encoders.
"""

import json
import sys
from pathlib import Path

from confirm18 import FROZEN, SHIPPED
from final17 import outside
from freeze18 import WAY, model_of

from skullbench import own
from skullbench.common import digest, rows, write
from skullid.identify import Identifier, load, save, save_pair
from skullid.species import SPECIES

NEW = Path("runs/models/north-33-pair.npz")
LOOKS = dict(ways=["photo", "alone"], cutter="BiRefNet_dynamic")
ENCODERS = {"colour-final": ("bioclip25-colour", False), "grey-final": ("bioclip25-grey", True)}  # encoder, looks without colour


def member(folder):
    """What the file has to know about one frozen run."""
    model, (encoder, grey) = model_of(folder, WAY), ENCODERS[Path(folder).parent.name]
    if set(model["names"].tolist()) - set(outside(model)) != set(SPECIES):
        raise ValueError("The list of names differs from the shipped one")
    return model, encoder, LOOKS | dict(grey=grey, outside=outside(model), sharpness=float(model["blend"]))


def pack():
    frozen, (_, old) = json.loads(FROZEN.read_text())["E018"], load(SHIPPED)
    how = {k: frozen[k] for k in ("sharpness", "agreement", "margin")} | dict(threshold=-9.0, refusal="similarity", lengths=old["lengths"])
    if len(frozen["folders"]) == 1:
        model, encoder, looks = member(frozen["folders"][0])
        save(NEW, model, encoder, **looks | how)
    else:
        halves = [NEW.with_name(f"half-{i}.npz") for i in range(2)]
        for path, folder in zip(halves, frozen["folders"], strict=True):
            model, encoder, looks = member(folder)
            save(path, model, encoder, **looks)
        save_pair(NEW, *halves, few=frozen["few"], **how)
        for path in halves:
            path.unlink()
    print(NEW, digest(NEW.read_bytes()), NEW.stat().st_size)


def test():
    table = [r for r in rows("results/E017/own.csv") if r["arm"] == "E017"]  # the same photographs and the same model file
    table = [r | {k: int(r[k]) for k in ("hit", "accepted", "listed", "family")} for r in table]
    identifier = Identifier(NEW)
    table += own.score("E018", identifier.fitted, identifier.settings, own.vectors(identifier))
    print(*own.told(table), sep="\n")
    write("results/E018/own.csv", table)


if __name__ == "__main__":
    dict(pack=pack, own=test)[sys.argv[1]]()
