"""Score frozen decisions against the second visual pass, with paired yield."""

import csv
import hashlib
from pathlib import Path

OUT = Path("runs/E003")
METHODS = ("unfiltered", "pixel", "conservative", "assisted", "hybrid")
HAZARDS = ("card", "ink", "jaw", "other")


def table(path):
    with path.open() as f:
        rows = list(csv.DictReader(f))
    keyed = {r["id"]: r for r in rows}
    if (
        len(keyed) != 40
        or len(rows) != 40
        or keyed.keys() != {f"{i:02}{v}" for i in range(1, 21) for v in "lp"}
    ):
        raise ValueError(path)
    return keyed


def combine(rule, first, ref):
    proposed = rule["flags"] != "missing"
    visual = first["call"] == "accept"
    if first["call"] not in {"accept", "reject", "hold", "missing"} or proposed == (
        first["call"] == "missing"
    ):
        raise ValueError(first)
    auto = bool(int(rule["conservative"]))
    hazards = set(ref["hazards"].split("|")) - {"none", "missing"}
    if not hazards <= set(HAZARDS) or proposed == (ref["hazards"] == "missing"):
        raise ValueError(ref)
    if ("ink" in hazards) != (ref["mark"] != "none"):
        raise ValueError(ref)
    safe = proposed and not hazards
    return dict(
        **rule,
        call=first["call"],
        hazards=ref["hazards"],
        mark=ref["mark"],
        safe=int(safe),
        unfiltered=int(proposed),
        assisted=int(visual),
        hybrid=int(auto or visual),
    )


def summary(rows, method):
    proposals = [r for r in rows if int(r["unfiltered"])]
    accepted = [r for r in rows if int(r[method])]
    unsafe = [r for r in accepted if not r["safe"]]
    safe = [r["id"] for r in accepted if r["safe"]]
    useful = sum(r["safe"] for r in rows)
    reviewed = 0
    if method == "assisted":
        reviewed = len(proposals)
    if method == "hybrid":
        reviewed = sum(not int(r["conservative"]) for r in proposals)
    return dict(
        method=method,
        proposals=len(proposals),
        unsafe_pool=len(proposals) - useful,
        useful_pool=useful,
        accepted=len(accepted),
        unsafe=len(unsafe),
        useful=len(safe),
        lost=useful - len(safe),
        specimens=len({k[:2] for k in safe}),
        pairs=sum(k.endswith("l") and k[:2] + "p" in safe for k in safe),
        reviews=reviewed,
        **{h: sum(h in r["hazards"].split("|") for r in unsafe) for h in HAZARDS},
    )


def write(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    d = Path(__file__).parent
    expected = (d / "manifest.sha256").read_text().strip()
    if hashlib.sha256((OUT / "manifest.csv").read_bytes()).hexdigest() != expected:
        raise ValueError("Source or crop drift. Do not reuse labels.")
    rules = table(OUT / "rules.csv")
    first = table(d / "first.csv")
    refs = table(d / "reference.csv")
    rows = [combine(r, first[k], refs[k]) for k, r in rules.items()]
    write(OUT / "views.csv", rows)
    write(
        OUT / "summary.csv",
        [
            dict(group=g, **summary([r for r in rows if g == "all" or r["collection"] == g], m))
            for g in ("all", "RMNH", "ZMA")
            for m in METHODS
        ],
    )


if __name__ == "__main__":
    main()
