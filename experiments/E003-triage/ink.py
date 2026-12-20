"""Measure the cost of dropping specimens and hypothetical recovery of marked views."""

from pathlib import Path

from evaluate import OUT, table, write


def analyze(rows, refs):
    marks = {k for k, r in rows.items() if "ink" in r["hazards"].split("|")}
    clean = {k for k, r in rows.items() if int(r["safe"])}
    marked_ids = {k[:2] for k in marks}
    ink_only = {k for k in marks if rows[k]["hazards"] == "ink"}
    plausible = {k for k in ink_only if refs[k]["salvage"] == "mask"}
    policies = {
        "discard_marked_specimens": {k for k in clean if k[:2] not in marked_ids},
        "clean_views": clean,
        "if_local_masks_work": clean | plausible,
        "if_all_ink_only_cleared": clean | ink_only,
    }
    return [
        dict(
            scenario=name,
            views=len(views),
            specimens=len({k[:2] for k in views}),
            pairs=sum(k.endswith("l") and k[:2] + "p" in views for k in views),
        )
        for name, views in policies.items()
    ]


if __name__ == "__main__":
    write(
        OUT / "ink.csv",
        analyze(table(OUT / "views.csv"), table(Path(__file__).with_name("reference.csv"))),
    )
