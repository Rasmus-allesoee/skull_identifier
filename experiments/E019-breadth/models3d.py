"""Search Sketchfab for downloadable skulls of every mammal. Lists only, nothing is downloaded.

Asks for each genus of the Mammal Diversity Database with "skull" and "cranium", and for each kind of animal by its English name, about one request every three seconds.
Goes on where it stopped. Everything lands in runs/E019/models/sketchfab.jsonl, one line per model with the searches that found it.
"""

import csv
import json
import time
from pathlib import Path

import requests

from skullbench.photos import AGENT

OUT = Path("runs/E019/models")
KEEP = (
    "uid",
    "name",
    "description",
    "publishedAt",
    "faceCount",
    "vertexCount",
    "isDownloadable",
    "license",
)
PAGES = 12


def searches():
    rows = [
        r for r in csv.DictReader(open("scratch/E019/data/mdd.csv")) if r.get("extinct") != "1"
    ]
    genera = sorted({r["genus"] for r in rows})
    kinds = sorted(
        {
            r["mainCommonName"].split()[-1].split("-")[-1].lower()
            for r in rows
            if r["mainCommonName"]
        }
    )
    return [f"{g} {w}" for g in genera for w in ("skull", "cranium")] + [
        f"{k} {w}" for k in kinds for w in ("skull", "cranium")
    ]


def ask(url, params=None):
    for n in range(8):
        r = requests.get(url, params=params, timeout=60, headers={"User-Agent": AGENT})
        if r.status_code == 200:
            return r.json()
        time.sleep(max(int(r.headers.get("retry-after", 0)), 120 * (n + 1)))  # it wants a rest
    raise SystemExit(f"Sketchfab answered {r.status_code}")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    path, done = OUT / "sketchfab.jsonl", OUT / "asked.json"
    asked = set(json.loads(done.read_text())) if done.exists() else set()
    held = {}
    if path.exists():
        held = {m["uid"]: m for m in map(json.loads, path.open())}
    todo = [q for q in searches() if q not in asked]
    print(len(todo), "searches to go", flush=True)
    for i, q in enumerate(todo, 1):
        url, params = (
            "https://api.sketchfab.com/v3/search",
            dict(type="models", downloadable="true", count=24, q=q),
        )
        for _ in range(PAGES):
            d = ask(url, params)
            for m in d["results"]:
                row = held.setdefault(m["uid"], {k: m.get(k) for k in KEEP} | dict(found=[]))
                row |= dict(
                    tags=[t["name"] for t in m["tags"]],
                    user=m["user"]["username"],
                    thumb=max(m["thumbnails"]["images"], key=lambda x: x["width"])["url"],
                    size=(m.get("archives") or {}).get("glb"),
                )
                row["found"].append(q)
            url, params = d.get("next"), None
            time.sleep(2.2)
            if not url:
                break
        asked.add(q)
        if i % 100 == 0 or i == len(todo):
            path.write_text("".join(json.dumps(m) + "\n" for m in held.values()))
            done.write_text(json.dumps(sorted(asked)))
            print(i, "of", len(todo), len(held), "models", flush=True)


if __name__ == "__main__":
    main()
