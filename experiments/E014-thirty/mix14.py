"""Development scores for thirty species, always without the tested finder's skulls.

mix14.py [--write]. Compares the frozen E013 recipe with two answers to missing museum
worlds, fewer finds per species, close-ups and less style suppression (amendment 1), and
three scores for refusing species that are not on the list.
"""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from skullbench.common import write
from skullbench.north import (  # noqa: F401  other scripts import them from here
    Data,
    confidence,
    macro,
    owner,
    posterior,
    separation,
    shares,
    sharpness,
    tally,
    threshold,
)
from skullid import worlds
from skullid.species import family

RESULTS = Path("results/E014")
FROZEN = json.loads(Path("experiments/E013-size-finders/frozen.json").read_text())
CHOSEN = Path(__file__).resolve().parent / "frozen.json"
FEW = 8
RELATIVES = {  # families of the species that stay off the list
    "Callosciurus notatus": "squirrels",
    "Sundasciurus tenuis": "squirrels",
    "Rattus rattus": "rats and mice",
    "Capra hircus": "cattle, sheep and goats",
    "Alces alces": "deer",
    "Muntiacus reevesi": "deer",
}


def separate(data, inside, strange, finds):
    """Sharpness, and for each refusal score its threshold and what gets past it."""
    tested = [r for r, t in zip(data.rows, finds, strict=True) if t]
    sharp = sharpness(inside[finds], [r["label"] for r in tested])
    known, unknown = confidence(inside[finds], sharp), confidence(strange, sharp)
    a, b, out = shares(tested), shares(data.strangers), []
    for name in known:
        cut = threshold(known[name], a)
        row = dict(score=name, separation=separation(known[name], unknown[name], a, b))
        out.append(row | dict(threshold=cut, strangers_named=float(b @ (unknown[name] >= cut))))
    return sharp, out


def chosen():
    """The setting frozen for the confirmation, in the form settings() yields."""
    frozen = json.loads(CHOSEN.read_text())
    return {k: frozen[k] for k in ("close", "mode", "limit", "shrinkage")}, frozen


def settings():
    """The three modes with and without a cap, then close-ups and less suppression."""
    for limit in (None, FEW):
        for mode in worlds.MODES:
            yield dict(close=False, mode=mode, limit=limit, shrinkage=FROZEN["shrinkage"])
    for close, shrinkage in ((False, 0.3), (True, 0.6), (True, 0.3)):
        for mode in worlds.MODES:
            yield dict(close=close, mode=mode, limit=None, shrinkage=shrinkage)


def evaluate(data, setting):
    """One row of the table, with the similarities behind it."""
    finds, outside = data.worlds == "finds", data.folds >= 0
    how = {k: v for k, v in setting.items() if k != "close"}
    inside, strange = data.held_out(**how)
    guess = data.names[np.nan_to_num(inside, nan=-9).argmax(1)]
    pick = lambda mask: [r for r, t in zip(data.rows, mask, strict=True) if t]  # noqa: E731
    hit, kin, false = tally(pick(finds), guess[finds])
    museums, _, _ = tally(pick(outside & ~finds), guess[outside & ~finds])
    named, times = false.most_common(1)[0]
    row = setting | dict(limit=setting["limit"] or "all", species=macro(hit), family=macro(kin))
    row |= dict(most_false=named, times=times, museums=sum(map(sum, museums.values())))
    return row | {k: f"{sum(hit[k])}/{len(hit[k])}" for k in sorted(hit)}, inside, strange, guess


if __name__ == "__main__":
    sides = {close: Data(close=close) for close in (False, True)}
    data = sides[False]
    print(len(data.rows), "references", Counter(data.worlds), len(data.strangers), "strangers")
    table, refusal = [], []
    final = chosen()[0] if CHOSEN.exists() else None
    for setting in settings():
        row, inside, strange, guess = evaluate(sides[setting["close"]], setting)
        table.append(row)
        print(*(f"{v:.3f}" if isinstance(v, float) else v for v in list(row.values())[:9]), flush=True)
        sharp, cuts = separate(data, inside, strange, data.worlds == "finds")
        refusal += [setting | dict(sharpness=sharp) | cut for cut in cuts]
        if setting == final:
            detail = [
                dict(key=r["key"], set=r["set"], kind=r["kind"], quality=r.get("quality", ""))
                | dict(truth=r["label"], guess=str(guess[i]), hit=int(guess[i] == r["label"]))
                | dict(family=int(family(guess[i]) == family(r["label"])))
                for i, r in enumerate(data.rows)
                if data.folds[i] >= 0
            ]
    if "--write" in sys.argv:
        RESULTS.mkdir(parents=True, exist_ok=True)
        write(RESULTS / "mixtures.csv", table)
        write(RESULTS / "refusal.csv", refusal)
        if final:
            write(RESULTS / "development.csv", detail)
