"""Test the one frozen change on skulls no encoder has seen. Refuses to run twice."""

import json
from math import comb
from pathlib import Path
from statistics import mean

import numpy as np
from encode12 import BANK, PANEL, cache, vectors
from freeze12 import NAME
from score12 import FOX, REFERENCE, RESULTS, predict, top
from suppress12 import suppressed
from synth12 import stacks

from skullbench import sets
from skullbench.common import lock, write

HERE = Path(__file__).resolve().parent
OUT = RESULTS / "confirmation.csv"
SNAPSHOT = "2024-05-01"  # GBIF snapshot behind the BioCLIP 2 training images


def paired(rows):
    """One-sided exact sign test over skulls where only one of the two is right."""
    won = sum(r["change"] > r["reference"] for r in rows)
    lost = sum(r["change"] < r["reference"] for r in rows)
    n = won + lost
    return won, lost, sum(comb(n, k) for k in range(won, n + 1)) / 2**n


def features_for(setting, bank, others):
    """Vectors of references and queries for one setting, whitened when it says so."""
    encoder, m = setting["encoder"], setting["input"]
    plain = {k: v[m] for name in (PANEL, NAME) for k, v in vectors(encoder, name).items()}
    if not setting.get("shrinkage"):
        return {k: {m: v} for k, v in plain.items()} | {
            k: {m: v[m]} for k, v in vectors(encoder, BANK).items()
        }
    labels = np.array([r["label"] for r in bank])
    new = suppressed(bank, others, stacks(encoder, bank)[m], plain, labels, setting["shrinkage"])
    return {k: {m: v} for k, v in new.items()}


def outcome(setting, bank, panel, fresh):
    m, style = setting["input"], setting["references"]
    features = features_for(setting, bank, panel + fresh)
    found = predict(bank, fresh, features, style, methods=(m,), pool=panel)
    return {r["key"]: (top(d), d[r["label"]]) for _, r, d in found}


if __name__ == "__main__":
    if OUT.exists():
        raise SystemExit("Already confirmed once. These skulls are development data now.")
    frozen = json.loads((HERE / "frozen.json").read_text())
    print("frozen change", lock(frozen), frozen)
    bank, _, _ = sets.load(BANK)
    panel, _, _ = sets.load(PANEL)
    fresh, _, _ = sets.load(NAME)
    if not all(cache(s["encoder"], NAME).exists() for s in (REFERENCE, frozen)):
        raise SystemExit("Encode the confirmation set first")
    old, new = (outcome(s, bank, panel, fresh) for s in (REFERENCE, frozen))
    rows = []
    for r in fresh:
        k = r["key"]
        rows.append(
            dict(
                key=k,
                truth=r["label"],
                quality=r["quality"],
                after_snapshot=r.get("created", "") >= SNAPSHOT,
                reference_guess=old[k][0],
                change_guess=new[k][0],
                reference=old[k][1],
                change=new[k][1],
            )
        )
    write(OUT, rows)
    for name, part in (
        ("all", rows),
        ("fox", [r for r in rows if r["truth"] == FOX]),
        ("fox after snapshot", [r for r in rows if r["after_snapshot"]]),
        ("fox clear", [r for r in rows if r["truth"] == FOX and r["quality"] == "clear"]),
        ("fox hard", [r for r in rows if r["truth"] == FOX and r["quality"] == "hard"]),
        ("squirrel", [r for r in rows if r["truth"] != FOX]),
    ):
        won, lost, p = paired(part)
        print(
            f"{name:20} n {len(part)} reference {mean(r['reference'] for r in part):.3f}",
            f"change {mean(r['change'] for r in part):.3f} won {won} lost {lost} p {p:.4f}",
        )
    for arm in ("reference_guess", "change_guess"):
        print(arm, "squirrels called fox", sum(r[arm] == FOX != r["truth"] for r in rows))
