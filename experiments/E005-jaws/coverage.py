"""Count reviewed palatal candidates for planning only."""

from collections import Counter
from pathlib import Path

from panel import HERE, locked, rows

species = {r["catalogNumber"]: r["species"] for r in rows(Path("runs/pairs.csv"))}
eligible = {
    c
    for (c, _, _), r in zip(locked(), rows(HERE / "reference.csv"), strict=True)
    if r["status"] == "clean"
}
for n, field in [(2, "usable"), (3, "safe")]:
    ids = {r["id"]: r["catalog"] for r in rows(Path(f"runs/E00{n}/manifest.csv"))}
    for r in rows(Path(f"results/E00{n}/views.csv")):
        if r["id"].endswith("p") and r.get("method", "warm") == "warm" and int(r[field]):
            eligible.add(ids[r["id"]])
counts = Counter(species[c] for c in eligible)
print(len(eligible), len(counts), counts.most_common())
