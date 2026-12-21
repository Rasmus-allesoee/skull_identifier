"""Compare controls and crop predictions on identical held-out groups."""

import json
from collections import Counter
from statistics import mean

from panel6 import HERE, OUT, RESULTS, checked, fingerprint, folds, write

from skullid.prototypes import fit, rank

METHODS = ("majority", "background", "crop")


def predict(panel, features, split):
    if len({r["group"] for r in panel}) != len(panel):
        raise ValueError("Require one row per independent group")
    for fold in sorted({r[split] for r in panel}):
        train = [r for r in panel if r[split] != fold]
        test = [r for r in panel if r[split] == fold]
        counts = Counter(r["label"] for r in train)
        if not counts or any(r["label"] not in counts for r in test):
            raise ValueError("Missing training class")
        majority = min(counts, key=lambda label: (-counts[label], label))
        heads = {
            method: fit((r["label"], features[r["group"]][method]) for r in train)
            for method in METHODS[1:]
        }
        for r in test:
            vectors = features[r["group"]]
            rankings = {m: rank(heads[m], vectors[m]) for m in heads}
            yield dict(
                group=r["group"],
                collection=r["collection"],
                held_out=fold,
                label=r["label"],
                majority=majority,
                background=rankings["background"][0],
                crop=rankings["crop"][0],
                crop_rank=rankings["crop"].index(r["label"]) + 1,
                crop_order="|".join(rankings["crop"]),
            )


def metrics(items, method):
    size = Counter(r["label"] for r in items)
    hits = Counter(r["label"] for r in items if r["label"] == r[method])
    return dict(
        n=len(items),
        classes=len(size),
        correct=hits.total(),
        accuracy=round(hits.total() / len(items), 5),
        macro=round(mean(hits[k] / size[k] for k in size), 5),
    )


def protocols(panel):
    sources = {r["collection"] for r in panel}
    shared = [
        r
        for r in panel
        if {s["collection"] for s in panel if s["label"] == r["label"]} == sources
    ]
    yield "pooled", panel, "fold"
    yield "no_fox", [r for r in panel if r["label"] != "Vulpes vulpes"], "fold"
    yield "shared", shared, "fold"
    yield "transfer", shared, "collection"


def run(panel, features):
    results = []
    summary = []
    confusion = []
    for name, subset, split in protocols(panel):
        items = list(predict(subset, features, split))
        results.extend(dict(protocol=name, **r) for r in items)
        for method in METHODS:
            for source in ("all", "RMNH", "ZMA"):
                group = [r for r in items if source == "all" or r["collection"] == source]
                summary.append(
                    dict(protocol=name, method=method, source=source, **metrics(group, method))
                )
            counts = Counter((r["label"], r[method]) for r in items)
            confusion.extend(
                dict(protocol=name, method=method, truth=a, prediction=b, n=n)
                for (a, b), n in sorted(counts.items())
            )
    RESULTS.mkdir(exist_ok=True, parents=True)
    write(RESULTS / "predictions.csv", results)
    write(RESULTS / "summary.csv", summary)
    write(RESULTS / "confusion.csv", confusion)
    sources = []
    for label in sorted({r["label"] for r in panel}):
        row = {"label": label}
        for source in ("RMNH", "ZMA"):
            group = [
                r
                for r in results
                if r["protocol"] == "pooled"
                and r["label"] == label
                and r["collection"] == source
            ]
            row[source] = len(group)
            row[source + "_correct"] = sum(r["crop"] == label for r in group)
        sources.append(row)
    write(RESULTS / "sources.csv", sources)


def load_features():
    data = checked()
    payload = json.loads((OUT / "vectors.json").read_text())
    protocol = (HERE / "protocol.md").read_text()
    if (
        fingerprint(data) != payload["lock"]
        or payload["lock"] not in protocol
        or payload["model"] not in protocol
    ):
        raise ValueError("Feature cache mismatch")
    if set(payload["features"]) != {r["key"] for r in data}:
        raise ValueError("Feature coverage mismatch")
    return folds(data), payload["features"]


if __name__ == "__main__":
    run(*load_features())
