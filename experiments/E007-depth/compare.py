"""Exact balanced depth curves and fixed-target expansion checks."""

import json
from collections import Counter, defaultdict
from statistics import mean

from freeze import HERE, OUT, RESULTS, load_features, lock, reviewed, write

from skullbench.evaluate import compare, compare_groups, winners

__all__ = ["compare", "compare_groups", "winners"]

SOURCES = ("RMNH", "ZMA")
METHODS = ("crop", "background", "majority")


def plans(records):
    old = [r for r in records if not r["key"].startswith("7-")]
    counts = Counter((r["collection"], r["label"]) for r in records)
    deep = [r for r in records if min(counts[src, r["label"]] for src in SOURCES) >= 3]
    shared = [
        r
        for r in old
        if all(
            any(t["label"] == r["label"] and t["collection"] == src for t in old)
            for src in SOURCES
        )
    ]
    for depth in (1, 2, None):
        yield "ten", depth, records, records
    for depth in (1, 2, 3):
        yield "eight", depth, deep, deep
    yield "original", None, shared, shared
    yield (
        "expanded",
        None,
        [r for r in records if r["label"] in {s["label"] for s in shared}],
        shared,
    )


def evaluate(records, features, methods=METHODS):
    if len(records) != len({r["key"] for r in records}):
        raise ValueError("Duplicate group")
    summary = []
    confusion = []
    individuals = []
    for panel, depth, pool, queries in plans(records):
        for target in SOURCES:
            train = [r for r in pool if r["collection"] != target]
            test = [r for r in queries if r["collection"] == target]
            hits = defaultdict(list)
            errors = Counter()
            for method, r, dist in compare(train, test, features, depth, methods):
                truth = r["label"]
                hits[method, truth].append(dist[truth])
                for label, mass in dist.items():
                    errors[method, truth, label] += mass
                if panel != "eight":
                    individuals.append(
                        dict(
                            panel=panel,
                            depth=depth or "all",
                            target=target,
                            group=r["key"],
                            truth=truth,
                            method=method,
                            expected_hit=round(dist[truth], 6),
                            modal_prediction=min(dist, key=lambda k: (-dist[k], k)),
                        )
                    )
            for method in methods:
                common = dict(panel=panel, depth=depth or "all", target=target, method=method)
                groups = [v for (m, _), v in hits.items() if m == method]
                summary.append(
                    dict(
                        **common,
                        n=len(test),
                        classes=len(groups),
                        train=len(groups) * depth if depth else len(train),
                        accuracy=round(mean(x for g in groups for x in g), 6),
                        macro=round(mean(map(mean, groups)), 6),
                    )
                )
                for (m, truth, label), mass in sorted(errors.items()):
                    if m == method and mass:
                        confusion.append(
                            dict(
                                **common,
                                truth=truth,
                                n=len(hits[m, truth]),
                                prediction=label,
                                expected_count=round(mass, 6),
                            )
                        )
    return summary, confusion, individuals


def main():
    records, _ = reviewed()
    cache = json.loads((OUT / "vectors.json").read_text())
    _, features = load_features()
    if (
        lock(records) != (HERE / "groups.sha256").read_text().strip()
        or lock(records) != cache["lock"]
        or cache["model"] not in (HERE.parent / "E006-baseline/protocol.md").read_text()
        or set(cache["vectors"]) != {r["key"] for r in records if r["key"].startswith("7-")}
    ):
        raise ValueError("Group or encoder mismatch")
    tables = evaluate(records, features | cache["vectors"])
    for filename, table in zip(("summary", "confusion", "specimens"), tables, strict=True):
        write(RESULTS / (filename + ".csv"), table)


if __name__ == "__main__":
    main()
