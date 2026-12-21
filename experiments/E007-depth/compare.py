"""Exact balanced depth curves and fixed-target expansion checks."""

import json
import math
from collections import Counter, defaultdict
from itertools import combinations
from statistics import mean

from freeze import HERE, OUT, RESULTS, load_features, lock, reviewed, write

from skullid.prototypes import fit, unit

SOURCES = ("RMNH", "ZMA")
METHODS = ("crop", "background", "majority")


def winners(draws):
    """Integrate over independent uniform subset draws, with lexical ties."""
    result = {}
    for label, values in draws.items():
        result[label] = mean(
            math.prod(
                sum((-s, label) < (-v, other) for v in rivals) / len(rivals)
                for other, rivals in draws.items()
                if other != label
            )
            for s in values
        )
    if not math.isclose(sum(result.values()), 1):
        raise ValueError("Invalid winner mass")
    return result


def compare(train, test, features, depth, methods=METHODS, *, candidates=None):
    if {r["collection"] for r in train} & {r["collection"] for r in test}:
        raise ValueError("Overlapping train and test")
    yield from compare_groups(train, test, features, depth, methods, candidates=candidates)


def compare_groups(train, test, features, depth, methods, *, candidates):
    """Allow mixed collections only for an explicitly group-held-out protocol."""
    keys = [r["key"] for r in train + test]
    if len(set(keys)) != len(keys):
        raise ValueError("Overlapping train and test or repeated specimen")
    observed = {r["label"] for r in test}
    labels = sorted(observed if candidates is None else candidates)
    if not observed or not observed.issubset(labels) or len(labels) != len(set(labels)):
        raise ValueError("Invalid target or candidate labels")
    counts = Counter(r["label"] for r in train)
    if set(counts) != set(labels) or (depth and min(counts.values()) < depth):
        raise ValueError("Unmatched classes")
    majority = labels[0] if depth else min(labels, key=lambda k: (-counts[k], k))
    for method in methods:
        prototypes = {}
        if method != "majority":
            for label in labels:
                pool = [r["key"] for r in train if r["label"] == label]
                prototypes[label] = [
                    fit((label, features[k][method]) for k in subset)[label]
                    for subset in combinations(pool, depth or len(pool))
                ]
        for r in test:
            if method == "majority":
                dist = {label: float(label == majority) for label in labels}
            else:
                q = unit(features[r["key"]][method])
                dist = winners(
                    {
                        k: [math.sumprod(q, p) for p in choices]
                        for k, choices in prototypes.items()
                    }
                )
            yield method, r, dist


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
