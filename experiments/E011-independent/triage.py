"""Thumbnails of open leads whose view is not stated. Review aid, never a model input."""

import hashlib
import json
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

from probe import LABELS, described, field, museum

from skullaudit.report import EXCLUDE, rights

OUT = Path("runs/E011")
THUMBS = Path("data/previews/e011-thumbs")
SKULL = re.compile(r"skull|crani")
UNSTATED = {"MNHN", "SGAV-and-NHMD"}
LIMIT = 600


def digest(value):
    return hashlib.sha256(value if isinstance(value, bytes) else value.encode()).hexdigest()


def text(m):
    return f"{m.get('title') or ''} {m.get('description') or ''}".casefold()


def ventral(m):
    return bool(SKULL.search(text(m)) and re.search(r"ventral|palat", text(m)))


def open_media(r):
    for m in r.get("media", []):
        license = rights(m.get("license") or "")
        if m.get("type") == "StillImage" and m.get("identifier") and license in ("cc0", "by"):
            if not EXCLUDE.search(text(m)):
                yield m, license


def leads():
    """Yield one row per open photograph with its physical-record identity."""
    for label in LABELS:
        for r in museum(label):
            inst = r["institutionCode"]
            prep = (r.get("preparations") or "").casefold()
            if "post-cranial" in prep or not (SKULL.search(prep) or inst in UNSTATED):
                continue
            for m, license in list(open_media(r))[:9]:
                if inst == "USNM" and not SKULL.search(text(m)):
                    continue
                url = m["identifier"]
                name = hashlib.md5(url.encode()).hexdigest()
                yield dict(
                    label=label,
                    source=inst,
                    record=str(r["key"]),
                    catalog=r.get("catalogNumber"),
                    url=url,
                    thumb=f"https://api.gbif.org/v1/image/cache/300x/occurrence/{r['key']}/media/{name}",
                    ventral=ventral(m),
                    rights=license,
                    credit=m.get("creator") or m.get("rightsHolder"),
                )
        seen = {r["id"]: r for r in field(label) + described(label)}
        order = sorted(seen, key=lambda k: digest(f"E011:{k}"))[:60]
        for key in order:
            r = seen[key]
            for p in r["photos"][:4]:
                if p.get("license_code") in ("cc0", "cc-by"):
                    yield dict(
                        label=label,
                        source="iNaturalist",
                        record=str(key),
                        catalog=f"observer {r['user']['id']}",
                        url=p["url"].replace("/square.", "/large."),
                        thumb=p["url"].replace("/square.", "/small."),
                        ventral=False,
                        rights=p["license_code"].removeprefix("cc-"),
                        credit=p["attribution"],
                    )


def path(r):
    return THUMBS / digest(r["thumb"])


def fetch(rows):
    failed = []
    for r in rows:
        if path(r).exists():
            continue
        time.sleep(0.2)
        got = subprocess.run(
            ["curl", "-fsSL", "--max-time", "25", "--max-filesize", "400000", r["thumb"]],
            capture_output=True,
        )
        if got.returncode:
            failed.append((r["source"], r["record"], got.returncode))
        else:
            path(r).write_bytes(got.stdout)
    return failed


if __name__ == "__main__":
    rows = [r for r in leads() if not (r["source"] == "USNM" and not r["ventral"])]
    OUT.mkdir(parents=True, exist_ok=True)
    THUMBS.mkdir(parents=True, exist_ok=True)
    (OUT / "leads.json").write_text(json.dumps(rows, indent=1))
    from collections import Counter

    print(len(rows), Counter((r["label"], r["source"]) for r in rows))
    if sys.argv[1:] == ["--fetch"]:
        if len(rows) > LIMIT:
            raise RuntimeError("Too many thumbnails")
        # GBIF proxies slow museum servers, so split its queue by source.
        lanes = {}
        for r in rows:
            lanes.setdefault((urlsplit(r["thumb"]).netloc, r["source"]), []).append(r)
        with ThreadPoolExecutor(4) as pool:
            for lane, failed in zip(lanes, pool.map(fetch, lanes.values()), strict=True):
                print(lane, len(lanes[lane]), "failed", len(failed), failed[:3])
