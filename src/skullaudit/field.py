"""Measure field-photo search pools and direct Wikimedia category membership."""

import json
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode


def query(name, api, **params):
    target = Path("data/raw/field") / (name + ".json")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        time.sleep(1.6)
        raw = subprocess.check_output(
            [
                "curl",
                "--compressed",
                "-fsSL",
                "--retry",
                "2",
                "--retry-delay",
                "20",
                "--max-time",
                "40",
                "-A",
                "SkullIdentifierResearch/0.1 (https://github.com/Rasmus-allesoee/skull_identifier)",
                api + "?" + urlencode(params),
            ]
        )
        data = json.loads(raw)
        if "error" in data:
            raise ValueError(data["error"])
        if name.startswith("pool-"):
            data["results"] = [
                dict(
                    id=r["id"],
                    taxon={
                        k: (r.get("taxon") or {}).get(k)
                        for k in ("name", "rank", "iconic_taxon_name")
                    },
                    user={"id": r["user"]["id"]},
                    photos=[
                        {k: p.get(k) for k in ("id", "license_code", "url", "attribution")}
                        for p in r["photos"]
                    ],
                )
                for r in data["results"]
            ]
            raw = json.dumps(data).encode()
        target.write_bytes(raw)
    return json.loads(target.read_bytes())


def main():
    Path("runs").mkdir(exist_ok=True)
    obs = "https://api.inaturalist.org/v1/observations"
    pools = {}
    for project in (488, 185480, 15561, 2897, 280785, 194914, None):
        key = str(project or "text")
        params = (
            {"project_id": project} if project else {"q": "skull", "search_on": "description"}
        )
        row = {}
        for name, extra in [
            ("all", {}),
            ("research", dict(quality_grade="research")),
            ("open", dict(quality_grade="research", photo_license="cc0,cc-by")),
        ]:
            res = query(
                key + name,
                obs,
                **params,
                **extra,
                photos="true",
                taxon_id=2,
                per_page=1,
            )
            row[name] = res["total_results"]
        pools[key] = row
        print(key, row, flush=True)
    Path("runs/field.json").write_text(json.dumps(pools, indent=2))
    for group in ("Mammal", "Bird", "Reptile", "Fish", "Amphibian"):
        r = query(
            group,
            "https://commons.wikimedia.org/w/api.php",
            action="query",
            list="categorymembers",
            cmtitle=f"Category:{group} skulls",
            cmlimit=500,
            format="json",
        )
        print(
            group,
            [(ns, sum(x["ns"] == ns for x in r["query"]["categorymembers"])) for ns in (6, 14)],
            "partial" if "continue" in r else "",
        )


if __name__ == "__main__":
    main()
