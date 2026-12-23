"""Genus and family of every species that teaches, from iNaturalist's own tree.

taxa17.py writes runs/E017/taxa.json as {species: [genus, family]}, and runs/E017/families.json with the family of genera
that only museums show, as GBIF knows them. Answers are cached.
"""

import json
import subprocess
import time
from pathlib import Path

from leads17 import OUT, leads

from skullbench.common import rows

GBIF = "https://api.gbif.org/v1/species/match?rank=GENUS&class=Mammalia&kingdom=Animalia&name="
CACHE = Path("data/raw/e017/taxa.json")
API = "https://api.inaturalist.org/v1/taxa/"


def tree(ids):
    """{taxon number: (name, rank)}, asking thirty at a time for what is not cached."""
    known = {int(k): v for k, v in json.loads(CACHE.read_text()).items()} if CACHE.exists() else {}
    todo = sorted(set(ids) - set(known))
    for n in range(0, len(todo), 30):
        some = ",".join(map(str, todo[n : n + 30]))
        cmd = ["curl", "-fsS", "--compressed", "-m", "60", "--retry", "3", "--retry-delay", "10"]
        found = json.loads(subprocess.check_output([*cmd, f"{API}{some}?per_page=30"]))["results"]
        known |= {t["id"]: (t["name"], t["rank"]) for t in found}
        known |= {i: ("", "gone") for i in todo[n : n + 30] if i not in known}
        CACHE.write_text(json.dumps(known))
        time.sleep(1.1)
    return known


if __name__ == "__main__":
    lines = {}
    for r in leads():
        lines.setdefault(r["label"], r["lineage"])
    # Only the last steps of a lineage can be a genus or a family.
    known = tree(i for line in lines.values() for i in line[5:])
    out = {}
    for label, line in lines.items():
        ranks = {known[i][1]: known[i][0] for i in line if i in known}
        out[label] = [ranks.get("genus", label.split()[0]), ranks.get("family", "unknown")]
    (OUT / "taxa.json").write_text(json.dumps(out, indent=1, sort_keys=True))
    print(len(out), "species", len({g for g, _ in out.values()}), "genera", len({f for _, f in out.values()}), "families")
    print([k for k, v in out.items() if v[1] == "unknown"][:10])
    known, found = {g for g, _ in out.values()}, {}
    museum = {r["label"].split()[0] for r in rows(OUT / "upload/museum/museum.csv")} | {"Sundasciurus"}
    for genus in sorted(museum - known):
        answer = json.loads(subprocess.check_output(["curl", "-fsS", "-m", "30", "--retry", "3", GBIF + genus]))
        found[genus] = answer.get("family", "unknown")
        time.sleep(0.2)
    (OUT / "families.json").write_text(json.dumps(found, indent=1))
    print(len(found), "genera from GBIF, unknown", [k for k, v in found.items() if v == "unknown"])
