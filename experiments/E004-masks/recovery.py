"""Reconcile visual and geometry checks against E003 specimen-level eligibility."""

import csv
from pathlib import Path

from audit import HERE, OUT, rows, save_table


def keyed(path):
    with path.open() as f:
        data = list(csv.DictReader(f))
    lookup = {(r["id"], r["variant"]): r for r in data}
    if len(lookup) != len(data):
        raise ValueError("Repeated mask")
    return lookup


def recovery(base, geometry, review):
    if geometry.keys() != review.keys():
        raise ValueError("Review and measurement keys differ")
    clean = {k for k, r in base.items() if r["safe"] == "1"}

    def specimens(keys):
        return {k[:2] for k in keys}

    def pairs(keys):
        return {s for s in specimens(keys) if {s + "l", s + "p"} <= keys}

    def passes(k):
        return (
            int(geometry[k]["outside_changes"]) == 0
            and int(geometry[k]["protected_overlap_px"]) == 0
            and all(
                review[k][flag] == "0" for flag in ("residual", "visible_loss", "uncertain")
            )
        )

    summary = []
    for policy in ("baseline", "box", "polygon", "after_review"):
        chosen = set()
        area = 0
        if policy != "baseline":
            for key, variant in geometry:
                if variant != "polygon":
                    continue
                if base[key]["hazards"] != "ink":
                    raise ValueError(key)
                pick = policy
                if policy == "after_review":
                    pick = "revision" if (key, "revision") in geometry else "polygon"
                item = (key, pick)
                area += int(geometry[item]["area_px"])
                if passes(item):
                    chosen.add(key)
        union = clean | chosen
        summary.append(
            dict(
                policy=policy,
                masked_px=area,
                views=len(union),
                specimens=len(specimens(union)),
                pairs=len(pairs(union)),
                added_views=len(chosen),
                added_specimens=len(specimens(union) - specimens(clean)),
                added_pairs=len(pairs(union) - pairs(clean)),
            )
        )
    return summary


if __name__ == "__main__":
    save_table(
        "recovery.csv",
        recovery(
            rows(Path("results/E003/views.csv")),
            keyed(OUT / "mask_metrics.csv"),
            keyed(HERE / "ratings.csv"),
        ),
    )
