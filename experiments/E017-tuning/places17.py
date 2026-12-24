"""Find skulls that several people photographed, by the place they were found in.

places17.py writes shared.csv with every locked or development photograph that has a teaching find of the same genus by another
finder within two kilometres. Development finds count as teaching for the locked ones, since the final model learns from them. One dog skull on a campus was posted by ten people over three years. Keeping finders apart does not catch that, so these
photographs take no part in any score. Places that iNaturalist hides on purpose cannot be found this way.
"""

import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from freeze17 import LISTED, STRANGERS
from leads17 import LEADS, OUT
from select17 import AGAIN
from teach17 import TABLE

from skullbench import sets
from skullbench.common import rows, write

SHARED = Path(__file__).resolve().parent / "shared.csv"
NEAR = 2.0  # kilometres


def shared():
    """Names of the photographs that take no part in a score."""
    return {r["name"] for r in rows(SHARED)}


def places():
    """{record: (finder, latitude, longitude)} and {photograph: record}."""
    spots, photos = {}, {}
    for line in LEADS.open():
        r = json.loads(line)
        photos[r["id"]] = r["record"]
        if r["where"]:
            spots[r["record"]] = (r["who"], *r["where"])
    return spots, photos


if __name__ == "__main__":
    spots, photos = places()
    bank = {f"{r['set']}/{r['key']}.jpg": r["record"] for r in csv.DictReader((OUT / "upload/bank/bank.csv").open())}
    record = lambda n: photos.get(Path(n).stem) if n.startswith("crops/") else bank[n]  # noqa: E731
    table = [r | dict(record=record(r["name"])) for r in rows(TABLE) if r["world"] == "finds"]
    teach = [r for r in table if r["record"] in spots]
    at = np.array([spots[r["record"]][1:] for r in teach])
    who, genus = np.array([spots[r["record"]][0] for r in teach]), np.array([r["genus"] for r in teach])
    first = np.array([r["role"] == "teach" for r in teach])  # development finders teach too once the settings are frozen
    tested = [dict(name=r["name"], genus=r["genus"], record=r["record"], set="development") for r in table if r["role"] == "check"]
    for s in (LISTED, STRANGERS, *AGAIN):
        tested += [dict(name=f"{s}/{r['key']}.jpg", genus=r["label"].split()[0], record=str(r["record"]), set=s) for r in sets.records_of(s)]
    out, hidden = [], Counter()
    for r in tested:
        if r["record"] not in spots:
            hidden[r["set"]] += 1
            continue
        finder, north, east = spots[r["record"]]
        away = np.hypot((at[:, 0] - north) * 111.2, (at[:, 1] - east) * 111.2 * np.cos(np.radians(north)))
        mine = (away < NEAR) & (genus == r["genus"]) & (who != finder) & (first | (r["set"] != "development"))
        if mine.any():
            out.append(dict(set=r["set"], name=r["name"], km=round(float(away[mine].min()), 2), finds=int(mine.sum())))
    write(SHARED, out)
    count, total = Counter(r["set"] for r in out), Counter(r["set"] for r in tested)
    print({s: f"{count[s]} of {total[s]}, {hidden[s]} without a place" for s in total})
