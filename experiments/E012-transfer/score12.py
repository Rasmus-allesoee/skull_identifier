"""Development comparison of every lever on the E011 skulls, with the frozen guards.

score12.py [ENCODER ...]. With no names it scores all encoders and writes the tables.
"""

import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path
from statistics import mean

import numpy as np
from encode12 import BANK, INPUTS, PANEL, vectors
from suppress12 import choose, leave_one_out, suppressed
from synth12 import path, stacks

from skullbench import sets
from skullbench.common import write
from skullbench.evaluate import compare_groups
from skullid.encoders import SPECS

RESULTS = Path("results/E012")
FOX = "Vulpes vulpes"
STYLES = ("naturalis", "other sources", "same source")
REFERENCE = dict(lever="plain", encoder="dinov2-s", input="rgb", references="naturalis")
FIELDS = tuple(REFERENCE)


def group(r):
    """Whole source left out together. Four one-fox museums count as one."""
    return r["source"] if r["source"] in ("USNM", "iNaturalist") else "small museums"


def references(style, bank, pool, query):
    """Training records allowed for one query under a reference style."""
    if style == "naturalis":
        return bank
    if style == "other sources":
        return bank + [r for r in pool if group(r) != group(query)]
    if style == "same source":  # what users would meet, never a transfer result
        return bank + [r for r in pool if r["key"] != query["key"]]
    raise ValueError(style)


def predict(bank, panel, features, style, methods=INPUTS, pool=None, depth=None):
    """Yield input, query and label distribution. Queries sharing references go together.

    Added references come from pool, which is the tested panel itself unless given.
    """
    pool = panel if pool is None else pool
    labels = sorted({r["label"] for r in bank})
    if style == "same source":
        batches = [[r] for r in panel]
    else:
        batches = defaultdict(list)
        for r in panel:
            batches[group(r)].append(r)
        batches = batches.values()
    for queries in batches:
        train = references(style, bank, pool, queries[0])
        yield from compare_groups(train, queries, features, depth, methods, candidates=labels)


def top(dist):
    return min(dist, key=lambda k: (-dist[k], k))


def inside(bank, features, plain, m):
    """Leave one Naturalis photograph out of references that may be averaged renderings."""
    labels, hits = sorted({r["label"] for r in bank}), defaultdict(list)
    for r in bank:
        rest = [x for x in bank if x["key"] != r["key"]]
        lookup = features | {"query": {m: plain[r["key"]][m]}}
        query = [dict(r, key="query")]
        for _, _, dist in compare_groups(rest, query, lookup, None, (m,), candidates=labels):
            hits[r["label"]].append(dist[r["label"]])
    return hits


def levers(encoder, bank, panel):
    """Yield lever name, input, feature lookup, Naturalis hits and chosen shrinkage."""
    refs, new = vectors(encoder, BANK), vectors(encoder, PANEL)
    for m in INPUTS:
        yield "plain", m, refs | new, inside(bank, refs, refs, m), ""
    if not path(encoder).exists():
        return
    labels = np.array([r["label"] for r in bank])
    for m, views in stacks(encoder, bank).items():
        styled = zip(bank, views.sum(1).tolist(), strict=True)
        styled = {r["key"]: {m: v} for r, v in styled}
        yield "synthetic", m, styled | new, inside(bank, styled, refs, m), ""
        shrinkage, table = choose(bank, views, labels)
        print(encoder, m, "shrinkage", shrinkage, {k: round(v, 3) for k, v in table.items()})
        plain = {k: v[m] for k, v in new.items()}
        white = suppressed(bank, panel, views, plain, labels, shrinkage)
        white = {k: {m: v} for k, v in white.items()}
        yield "suppressed", m, white, leave_one_out(views, labels, shrinkage), shrinkage


def score(encoder):
    bank, panel = sets.load(BANK)[0], sets.load(PANEL)[0]
    predictions, naturalis = [], []
    for lever, m, features, hits, shrinkage in levers(encoder, bank, panel):
        head = dict(lever=lever, encoder=encoder, input=m)
        for k, v in sorted(hits.items()):
            naturalis.append(head | dict(shrinkage=shrinkage, truth=k, n=len(v), correct=sum(v)))
        for style in STYLES:
            for _, r, dist in predict(bank, panel, features, style, methods=(m,)):
                row = dict(references=style, key=r["key"], kind=r["kind"], source=r["source"])
                row |= dict(truth=r["label"], guess=top(dist), hit=dist[r["label"]])
                predictions.append(head | row)
    return predictions, naturalis


def cells(rows):
    out = defaultdict(list)
    for r in rows:
        out[r["kind"], r["truth"]].append(r["hit"])
    return out


def false_fox(rows):
    return sum(r["guess"] == FOX != r["truth"] for r in rows)


def summarise(predictions, naturalis):
    """One row per setting with both panels, all four guards and eligibility."""
    runs, loo = defaultdict(list), defaultdict(list)
    for r in predictions:
        runs[tuple(r[f] for f in FIELDS)].append(r)
    for r in naturalis:
        loo[r["lever"], r["encoder"], r["input"]].append(r["correct"] / r["n"])
    base = tuple(REFERENCE.values())
    old, out = cells(runs[base]), []

    def panels(rows):
        c = cells(rows)
        return mean(mean(v) for k, v in c.items() if k[0] == "collection"), mean(c["field", FOX])

    a0, b0 = panels(runs[base])
    for name, rows in runs.items():
        lever, encoder, m, style = name
        new, (a, b) = cells(rows), panels(rows)
        deployed = runs[lever, encoder, m, "same source"] if style != "naturalis" else rows
        lost = {k: sum(old[k]) - sum(v) for k, v in new.items() if len(v) >= 5}
        guards = dict(
            false_fox=false_fox(rows) <= false_fox(runs[base]) + 1,
            species=max(lost.values()) <= 1,
            naturalis=mean(loo[name[:3]]) >= mean(loo[base[:3]]) - 0.05,
            deployed=false_fox(deployed) <= false_fox(runs[base]) + 1,
        )
        better = a >= a0 and b >= b0
        out.append(
            dict(zip(FIELDS, name, strict=True))
            | dict(museums=a, finder_fox=b, score=(a + b) / 2, naturalis_loo=mean(loo[name[:3]]))
            | dict(false_fox=false_fox(rows), deployed_false_fox=false_fox(deployed))
            | dict(worst_loss=max(lost.values()))
            | dict(fails=" ".join(["panels"] * (not better) + [k for k, v in guards.items() if not v]))
            | dict(eligible=style != "same source" and better and all(guards.values()))
        )
    return sorted(out, key=lambda r: (r["references"] == "same source", -r["score"]))


if __name__ == "__main__":
    names = [e for e in SPECS if e in (sys.argv[1:] or SPECS)]
    with Pool(2) as pool:
        parts = pool.map(score, names, chunksize=1)
    predictions, naturalis = (sum(x, []) for x in zip(*parts, strict=True))
    settings = summarise(predictions, naturalis)
    for r in settings:
        numbers = (f"{r[k]:.3f}" for k in ("museums", "finder_fox", "score", "naturalis_loo"))
        tail = (r["false_fox"], r["deployed_false_fox"], f"{r['worst_loss']:g}", r["fails"] or ("ELIGIBLE" if r["eligible"] else "ceiling"))
        print(*(f"{r[k]:13}" for k in FIELDS), *numbers, *tail)
    if not sys.argv[1:]:
        RESULTS.mkdir(parents=True, exist_ok=True)
        write(RESULTS / "predictions.csv", predictions)
        write(RESULTS / "naturalis.csv", naturalis)
        write(RESULTS / "settings.csv", settings)
        species = defaultdict(list)
        for r in predictions:
            species[tuple(r[k] for k in (*FIELDS, "kind", "truth"))].append(r["hit"])
        rows = [
            dict(zip((*FIELDS, "kind", "truth"), k, strict=True)) | dict(n=len(v), correct=sum(v))
            for k, v in species.items()
        ]
        write(RESULTS / "species.csv", rows)
