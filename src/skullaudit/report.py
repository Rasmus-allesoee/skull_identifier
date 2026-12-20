"""Reduce cached GBIF pages to redistributable counts and a local review queue."""

import csv
import gzip
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from skullaudit.discover import ROOT

CRANIUM = re.compile(
    r"skull|cranium|crania\b|crâne|cráneo|crânio|schädel|schedel|kranie|kranium|tengkorak|頭骨|头骨|череп|czaszka"
)
EXCLUDE = re.compile(
    r"mandib|dentary|lower jaw|label|catalog|card|ledger|x.ray|radiograph|tomograph|sketchfab|3d model|\bct\b|postcran|microct"
)
VIEW = re.compile(
    r"dorsal|ventral|lateral|anterior|posterior|frontal|occipital|superior|inferior"
)


def rights(value):
    value = value.strip().lower()
    if re.fullmatch(r"https?://creativecommons.org/publicdomain/zero/1\.0/?", value):
        return "cc0"
    if re.fullmatch(r"https?://creativecommons.org/licenses/by/[1-4]\.\d/?", value):
        return "by"
    if "by-nc" in value:
        return "nc"
    if "by-sa" in value:
        return "sa"
    return "review"


def classify(m):
    text = " ".join([m.get("title", ""), m.get("description", "")]).casefold().replace("_", " ")
    if EXCLUDE.search(text):
        return "excluded"
    if CRANIUM.search(text):
        return "explicit"
    if VIEW.search(text):
        return "view"
    return "other"


def rows(paths):
    seen = set()
    for path in paths:
        with gzip.open(path) as f:
            for r in json.load(f)["results"]:
                if r["key"] in seen:
                    continue
                seen.add(r["key"])
                yield r


def csvout(path, fields, lines):
    with path.open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(lines)


def report(paths, out, queue):
    counts = Counter()
    providers = defaultdict(Counter)
    labels = defaultdict(set)
    sources = defaultdict(set)
    views = defaultdict(set)
    assets = defaultdict(set)
    vouchers = defaultdict(set)
    classes = defaultdict(set)
    datasets = Counter()
    groups = Counter()
    pending = []
    for r in rows(paths):
        counts["records"] += 1
        datasets[r["datasetKey"]] += 1
        if r.get("genus") == "Homo" or r.get("species", "").startswith("Homo "):
            counts["human_omitted"] += 1
            continue
        inst = r.get("institutionCode", "?").upper()
        group = r.get("class", "unknown")
        p = providers[inst]
        p["records"] += 1
        for m in r.get("media", []):
            if m.get("type") != "StillImage" or not m.get("identifier"):
                continue
            category = classify(m)
            license = rights(m.get("license", ""))
            counts["image_links"] += 1
            p["links"] += 1
            if category == "explicit":
                p[license] += 1
            if license not in {"cc0", "by"}:
                continue
            p["open_" + category] += 1
            if category != "explicit":
                continue
            url = m["identifier"]
            name = r.get("species", "")
            cat = r.get("catalogNumber", "").strip()
            voucher = (inst, r.get("collectionCode", "").upper(), cat.upper())
            view = set(
                VIEW.findall((m.get("title", "") + " " + m.get("description", "")).lower())
            )
            pending.append((r["key"], url, voucher, name, group, view, license))
            assets[url].add(voucher)
            if cat and name:
                labels[voucher].add(name)
    with queue.open("w") as f:
        seen = set()
        for key, url, voucher, name, group, view, license in pending:
            if url in seen:
                continue
            seen.add(url)
            inst = voucher[0]
            eligible = bool(
                name and voucher[2] and len(assets[url]) == 1 and len(labels[voucher]) == 1
            )
            f.write(
                json.dumps(
                    dict(
                        gbif=key,
                        asset=url,
                        voucher=voucher,
                        species=name,
                        group=group,
                        views=sorted(view),
                        rights=license,
                        counted=eligible,
                    )
                )
                + "\n"
            )
            if not eligible:
                continue
            groups[group] += 1
            sources[name].add(inst)
            views[voucher].update(view)
            vouchers[name].add(voucher)
            classes[group].add(name)
    counts["explicit_open_urls"] = len(assets)
    counts["named_unambiguous_urls"] = sum(groups.values())
    counts["voucher_proxies"] = sum(map(len, vouchers.values()))
    counts["species_labels"] = len(vouchers)
    counts["providers"] = len(providers)
    counts["multi_provider_species"] = sum(len(x) > 1 for x in sources.values())
    counts["multiple_view_terms"] = sum(len(x) > 1 for x in views.values())
    for k in (5, 10, 20, 50):
        counts[f"species_ge_{k}"] = sum(len(x) >= k for x in vouchers.values())
    metrics = [
        "records",
        "links",
        "cc0",
        "by",
        "nc",
        "sa",
        "review",
        "open_view",
        "open_other",
        "open_excluded",
    ]
    csvout(
        out / "providers.csv",
        ["institution", *metrics],
        ([i, *[p[k] for k in metrics]] for i, p in sorted(providers.items())),
    )
    csvout(
        out / "species.csv",
        ["species", "voucher_proxies", "multiple_view_terms", "institutions"],
        (
            [
                name,
                len(v),
                sum(len(views[x]) >= 2 for x in v),
                "|".join(sorted(sources[name])),
            ]
            for name, v in sorted(vouchers.items(), key=lambda x: (-len(x[1]), x[0]))
        ),
    )
    csvout(out / "datasets.csv", ["gbif_dataset_key", "records"], datasets.most_common())
    summary = dict(
        counts=counts,
        groups={g: dict(urls=n, species=len(classes[g])) for g, n in groups.items()},
    )
    (out / "gbif.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    return summary


def main():
    paths = sorted(ROOT.glob("*/*/*.json.gz"))
    if not paths:
        raise SystemExit("Run discovery first")
    out = Path("runs/audit")
    out.mkdir(parents=True, exist_ok=True)
    csvout(
        out / "pages.csv",
        ["path", "sha256"],
        (
            (
                str(p.relative_to(ROOT)),
                hashlib.sha256(gzip.decompress(p.read_bytes())).hexdigest(),
            )
            for p in paths
        ),
    )
    print(report(paths, out, Path("runs/review.jsonl")))


if __name__ == "__main__":
    main()
