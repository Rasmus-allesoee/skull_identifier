"""Combine frozen visual judgments and geometry into view and specimen counts."""

import csv
from pathlib import Path
from statistics import median

from sample import OUT

HERE = Path(__file__).parent


def table(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    keyed = {r["id"]: r for r in rows}
    if len(keyed) != len(rows):
        raise ValueError("Duplicate view ID")
    return keyed


def score(metrics, ratings, method):
    ids = {f"{i:02}{v}" for i in range(1, 25) for v in "lp"}
    if metrics.keys() != ids or ratings.keys() != ids:
        raise ValueError("Incomplete panel")
    rows = []
    for key, m in metrics.items():
        a = ratings[key]
        text = a[method + "_text"]
        if (text == "no_crop") != (m["predicted"] == "0"):
            raise ValueError(key)
        present = a["condition"] != "absent"
        hit = present and float(m["recall"]) >= 0.95 and float(m["iou"]) >= 0.50
        retained = a[method + "_teeth"] == "1"
        if retained and (a["upper_teeth"] != "1" or not int(m["predicted"])):
            raise ValueError(key)
        usable = (
            hit
            and text == "none"
            and a["condition"] == "ok"
            and (a["upper_teeth"] == "0" or retained)
        )
        rows.append(
            dict(
                **m,
                method=method,
                present=int(present),
                hit=int(hit),
                text=text,
                teeth_visible=int(a["upper_teeth"]),
                teeth_kept=int(retained),
                usable=int(usable),
            )
        )
    return rows


def summarize(rows):
    keep = {r["id"] for r in rows if r["usable"]}

    def count(k):
        return sum(int(r[k]) for r in rows)

    return dict(
        views=len(rows),
        proposed=count("predicted"),
        crania=count("present"),
        hits=count("hit"),
        visible=count("teeth_visible"),
        retained=count("teeth_kept"),
        marks=sum(r["text"] not in ("none", "no_crop") for r in rows),
        clean=count("usable"),
        with_teeth=sum(r["usable"] * r["teeth_kept"] for r in rows),
        either=len({k[:2] for k in keep}),
        both=sum(k.endswith("l") and k[:2] + "p" in keep for k in keep),
        median_width=median(int(r["ref_width"]) for r in rows if r["present"]),
    )


def write(name, rows):
    with (OUT / name).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    ratings = table(HERE / "ratings.csv")
    summaries = []
    all_views = []
    for method in ["base", "warm"]:
        views = score(table(OUT / method / "metrics.csv"), ratings, method)
        all_views.extend(views)
        for group in ("all", "RMNH", "ZMA", "bat", "rodent", "mustelid", "large", "l", "p"):
            subset = [
                r for r in views if group in ("all", r["collection"], r["group"], r["id"][-1])
            ]
            summaries.append(dict(method=method, subset=group, **summarize(subset)))
    write("views.csv", all_views)
    write("summary.csv", summaries)


if __name__ == "__main__":
    main()
