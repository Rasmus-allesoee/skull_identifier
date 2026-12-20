"""Page through two iNaturalist projects. Keep sensitive observation metadata local."""

import json
from collections import Counter
from pathlib import Path

from skullaudit.field import query
from skullaudit.report import csvout


def main():
    seen = {}
    totals = {}
    for project in [488, 185480]:
        n = 0
        for page in range(1, 51):
            data = query(
                f"pool-{project}-{page}",
                "https://api.inaturalist.org/v1/observations",
                project_id=project,
                photos="true",
                taxon_id=2,
                photo_license="cc0,cc-by",
                quality_grade="research",
                per_page=200,
                page=page,
                order_by="id",
                order="asc",
            )
            for r in data["results"]:
                n += 1
                seen[r["id"]] = r
            print(project, page, n, flush=True)
            if n >= data["total_results"] or not data["results"]:
                break
        totals[project] = n
    summarize(seen, totals)


def summarize(seen, totals):
    taxa = Counter()
    photos = set()
    observers = set()
    counts = Counter()
    for r in seen.values():
        t = r.get("taxon") or {}
        if t.get("rank") != "species" or t.get("name", "").startswith("Homo "):
            continue
        usable = {p["id"] for p in r["photos"] if p.get("license_code") in ("cc0", "cc-by")}
        if not usable:
            continue
        taxa[t["name"]] += 1
        counts[t.get("iconic_taxon_name", "?")] += 1
        observers.add(r["user"]["id"])
        photos.update(usable)
    report = dict(
        project_rows=totals,
        union=len(seen),
        species_rank_observations=sum(taxa.values()),
        photos=len(photos),
        observers=len(observers),
        species=len(taxa),
        depth={n: sum(x >= n for x in taxa.values()) for n in (5, 10, 20, 50)},
        groups=counts,
        top=taxa.most_common(20),
    )
    Path("runs/audit").mkdir(parents=True, exist_ok=True)
    csvout(Path("runs/audit/inat-species.csv"), ["species", "observations"], taxa.most_common())
    Path("runs/inat.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
