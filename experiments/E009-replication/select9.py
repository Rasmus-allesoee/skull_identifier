"""Recount groups in the pinned archive before any selective acquisition."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E009")
RESULTS = Path("results/E009")
sys.path.insert(0, str(HERE.parent / "E008-background"))
sys.path.insert(0, str(HERE.parent / "E007-depth"))
from pilot import QUOTA, acquire, rows, select, source, write  # noqa: E402
from study import lock  # noqa: E402

LABELS = sorted(QUOTA)
PIP = "Pipistrellus pipistrellus"


def plan():
    prior = json.loads(Path("runs/E007/audit.json").read_text())
    clean = [{k: v for k, v in r.items() if k not in ("sha", "box")} for r in prior]
    if lock(clean) != (HERE.parent / "E007-depth/selection.sha256").read_text().strip():
        raise ValueError("Check prior exclusions")
    quotas = {label: (0 if label == PIP else 3, 3) for label in LABELS}
    panel, cells = select(quotas, experiment=9, exclude=prior)
    previous = rows("results/E007/availability.csv")
    availability = []
    for c, old in zip(cells, previous, strict=True):
        if (c["label"], c["collection"], c["unseen_groups"]) != (
            old["label"],
            old["collection"],
            int(old["remaining"]),
        ):
            raise ValueError("Prior depth mismatch")
        availability.append(
            dict(
                label=c["label"],
                collection=c["collection"],
                training=int(old["total"]),
                available=c["unseen_groups"],
                selected=c["selected"],
                remaining=c["unseen_groups"] - c["selected"],
            )
        )
    if len(panel) != 57 or len({source(r) for r in panel}) != 57:
        raise ValueError("Acquisition bound or linkage changed")
    return panel, availability


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    RESULTS.mkdir(exist_ok=True, parents=True)
    panel, cells = plan()
    if sys.argv[1:] == ["--plan"]:
        print(lock(panel), "cached", sum(source(r).exists() for r in panel))
        write(RESULTS / "coverage.csv", cells)
    elif (
        sys.argv[1:] in ([], ["--fetch"])
        and lock(panel) == (HERE / "selection.sha256").read_text().strip()
    ):
        acquire(panel, sys.argv[1:] == ["--fetch"], OUT)
    else:
        raise ValueError("Check arguments and selection")
