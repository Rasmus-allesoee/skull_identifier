"""Score frozen original and fusion arms with identical training choices."""

import json
from pathlib import Path
from statistics import mean

from freeze9 import HERE, LABELS, OUT, digest, prepare, write
from select9 import RESULTS

# isort: split
from compare import SOURCES, compare

from skullid.prototypes import unit

METHODS = ("crop", "fusion")


def load():
    from encode8 import MODEL_SHA, masks_hash
    from masks import MODELS

    for line in (HERE / "training.sha256").read_text().splitlines():
        checksum, path = line.split()
        if digest(Path(path).read_bytes()) != checksum:
            raise ValueError("Training cache changed")
    train, bank, features, queries, images, fingerprint = prepare()
    previous = json.loads(Path("runs/E008/vectors.json").read_text())
    new = json.loads((OUT / "vectors.json").read_text())
    if (
        fingerprint != (HERE / "groups.sha256").read_text().strip()
        or new["panel"] != fingerprint
        or new["model"] != MODEL_SHA
        or previous["model"] != MODEL_SHA
        or previous["masks"] != masks_hash(bank)
        or new["mask"] != MODELS["u2netp"]
        or set(new["data"]) != set(images)
        or set(previous["data"]) != set(bank)
    ):
        raise ValueError("Stale features")
    features.update(new["data"])
    for key, row in features.items():
        silhouette = previous["data"][key]["silhouette"] if key in bank else row["silhouette"]
        row["fusion"] = unit(row["crop"]) + unit(silhouette)
    return train, queries, features


def evaluate(train, queries, features):
    if len({r["key"] for r in train + queries}) != len(train + queries):
        raise ValueError("Group overlap")
    shared = set.intersection(
        *({r["label"] for r in queries if r["collection"] == src} for src in SOURCES)
    )
    paired, species, summary, errors = [], [], [], []
    for depth in (1, 2, None):
        for target in SOURCES:
            pool = [r for r in train if r["collection"] != target]
            test = [r for r in queries if r["collection"] == target]
            common = dict(depth=depth or "all", target=target)
            scores = {r["key"]: dict(**common, group=r["key"], truth=r["label"]) for r in test}
            for method, r, dist in compare(
                pool, test, features, depth, METHODS, candidates=LABELS
            ):
                row = scores[r["key"]]
                row[method] = dist[r["label"]]
                row[method + "_mode"] = min(dist, key=lambda k: (-dist[k], k))
                for label, mass in dist.items():
                    if mass and label != r["label"]:
                        errors.append(
                            dict(
                                **common,
                                group=r["key"],
                                truth=r["label"],
                                method=method,
                                predicted=label,
                                frequency=mass,
                            )
                        )
            paired.extend(scores.values())
            cells = []
            for label in sorted({r["label"] for r in test}):
                group = [s for s in scores.values() if s["truth"] == label]
                cells.append(
                    dict(
                        **common,
                        truth=label,
                        n=len(group),
                        **{m: mean(s[m] for s in group) for m in METHODS},
                    )
                )
            species.extend(cells)
            for scope in ("shared", "all"):
                subset = [c for c in cells if scope == "all" or c["truth"] in shared]
                summary.append(
                    dict(
                        **common,
                        scope=scope,
                        targets=sum(c["n"] for c in subset),
                        species=len(subset),
                        candidates=len(LABELS),
                        training=len(LABELS) * depth if depth else len(pool),
                        **{m: mean(c[m] for c in subset) for m in METHODS},
                    )
                )
    if len(paired) != len(queries) * 3:
        raise ValueError("Missing target")
    for table in (paired, species, summary):
        for row in table:
            row["delta"] = row["fusion"] - row["crop"]
    return dict(paired=paired, species=species, summary=summary, errors=errors)


if __name__ == "__main__":
    for name, table in evaluate(*load()).items():
        write(
            RESULTS / (name + ".csv"),
            [
                {k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()}
                for row in table
            ],
        )
