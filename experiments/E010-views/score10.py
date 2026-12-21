"""Matched view transfer and a separate mixed-collection specimen holdout."""

import json
from collections import Counter
from pathlib import Path
from statistics import mean

from freeze10 import HERE, OUT, RESULTS, cell, digest, lock, reviewed, write

# isort: split
from compare import SOURCES, compare, compare_groups

from skullid.prototypes import unit

ARMS = ("pal", "side", "pal_side", "side_pal", "both")


def load():
    from encode8 import MODEL_SHA
    from masks import MODELS
    from score9 import load as prior

    checksum, path = (HERE / "palatal.sha256").read_text().split()
    if digest(Path(path).read_bytes()) != checksum:
        raise ValueError("Palatal feature drift")
    train, queries, pal = prior()
    old = {r["key"]: r for r in train + queries}
    _, _, group, images = reviewed()
    new = json.loads((OUT / "vectors.json").read_text())
    if (
        lock(group) != (HERE / "groups.sha256").read_text().strip()
        or new["panel"] != lock(group)
        or new["model"] != MODEL_SHA
        or new["mask"] != MODELS["u2netp"]
        or set(new["data"]) != set(images)
    ):
        raise ValueError("Feature mismatch")
    pairs = {}
    for r in group:
        k = r["key"]
        if (
            cell(r) != cell(old[k])
            or r["catalog"] != old[k]["catalog"]
            or r["pal_sha"] != old[k]["sha"]
        ):
            raise ValueError("Wrong partner")
        side = new["data"][k]
        pairs[k] = {
            "rgb": (pal[k]["crop"], side["crop"]),
            "fusion": (pal[k]["fusion"], unit(side["crop"]) + unit(side["silhouette"])),
        }
    return group, pairs


def arms(pal, side, query):
    return dict(
        pal=pal,
        side=side,
        pal_side=side if query else pal,
        side_pal=pal if query else side,
        both=unit(pal) + unit(side),
    )


def plans(group):
    counts = Counter(map(cell, group))
    for panel, min_n, depths in [("transfer", 1, (1, None)), ("binary", 2, (1, 2))]:
        subset = [r for r in group if all(counts[r["label"], s] >= min_n for s in SOURCES)]
        for depth in depths:
            for target in SOURCES:
                yield (
                    panel,
                    depth,
                    [r for r in subset if r["collection"] != target],
                    [r for r in subset if r["collection"] == target],
                )
    for q in group:
        yield "mixed", 1, [r for r in group if r["key"] != q["key"]], [q]


def predict(group, pairs):
    if len(group) != len({r["key"] for r in group}):
        raise ValueError("Repeated group")
    for panel, depth, train, test in plans(group):
        labels = sorted({r["label"] for r in train})
        scorer = compare_groups if panel == "mixed" else compare
        for model in ("rgb", "fusion"):
            queries = {r["key"] for r in test}
            views = {k: arms(*row[model], k in queries) for k, row in pairs.items()}
            rows = {
                r["key"]: dict(
                    panel=panel,
                    depth=depth or "all",
                    model=model,
                    target=r["collection"],
                    group=r["key"],
                    truth=r["label"],
                )
                for r in test
            }
            for arm, r, dist in scorer(train, test, views, depth, ARMS, candidates=labels):
                row = rows[r["key"]]
                row[arm] = dist[r["label"]]
                row[arm + "_mode"] = min(dist, key=lambda label: (-dist[label], label))
            yield from rows.values()


def aggregate(paired):
    cells = []
    summary = []
    for panel, depth, model in sorted(
        {(r["panel"], r["depth"], r["model"]) for r in paired}, key=str
    ):
        subset = [
            r for r in paired if (r["panel"], r["depth"], r["model"]) == (panel, depth, model)
        ]
        directions = []
        for target in ["pooled"] if panel == "mixed" else SOURCES:
            items = [r for r in subset if target == "pooled" or r["target"] == target]
            common = dict(panel=panel, depth=depth, model=model, target=target)
            scores = []
            for label in sorted({r["truth"] for r in items}):
                matches = [r for r in items if r["truth"] == label]
                scores.append(
                    dict(
                        **common,
                        truth=label,
                        n=len(matches),
                        **{k: mean(r[k] for r in matches) for k in ARMS},
                    )
                )
            cells.extend(scores)
            directions.append(
                dict(
                    **common,
                    n=len(items),
                    species=len(scores),
                    **{k: mean(r[k] for r in scores) for k in ARMS},
                )
            )
        summary.extend(directions)
        if panel != "mixed":
            summary.append(
                dict(
                    panel=panel,
                    depth=depth,
                    model=model,
                    target="mean",
                    n=len(subset),
                    species=len(scores),
                    **{k: mean(r[k] for r in directions) for k in ARMS},
                )
            )
    return cells, summary


if __name__ == "__main__":
    paired = list(predict(*load()))
    cells, summary = aggregate(paired)
    for name, table in (("paired", paired), ("species", cells), ("summary", summary)):
        write(
            RESULTS / (name + ".csv"),
            [
                {k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()}
                for row in table
            ],
        )
