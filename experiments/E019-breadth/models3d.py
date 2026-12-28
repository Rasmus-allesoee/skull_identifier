"""Search Sketchfab for downloadable skulls of every mammal. Lists only, nothing is downloaded.

models3d.py          searches
models3d.py count    gives every model a species where its words allow it and writes results/E019/models3d.csv

Asks for each genus of the Mammal Diversity Database with "skull" and "cranium", and for each kind of animal by its English name, about one request every three seconds.
Goes on where it stopped. Everything lands in runs/E019/models/sketchfab.jsonl, one line per model with the searches that found it.
"""

import csv
import json
import re
import sys
import time
from collections import Counter, defaultdict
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


# Words that say it is something else, a part, a game or a work of art. Skulls of people and their kin stay out as well.
NOT = re.compile(
    r"""dire.?wol|sab(er|re).?tooth|\baxe\b|horror|knight|x.?ray|sketch|hybrid|skelet|skull.?bottom|\bdel\b|low.?poly|game|stylis|styliz|sculpt|zbrush|helmet|mask\b|pendant|ring\b|jewel|ornament|decor|tattoo|cartoon|fantasy|demon|dragon|alien|zombie|voronoi|lamp|vase|mug|candle|stand\b|holder
    |endocast|brain|airway|inner.?ear|cochlea|vertebra|femur|humerus|pelvis|scapula|sacrum|footprint|\btracks?\b|muscle|taxiderm|\bfossil|extinct|pleistocene|miocene|eocene|oligocene|pliocene|holotype
    |homo\b|human|hominin|hominid|neandert|australopith|paranthrop|denisov|\bbird|dinosaur|reptil|turtle|crocod|alligator|lizard|snake|\bfish""".replace(
        "\n", ""
    ).replace(" ", ""),
    re.I,
)
PART = re.compile(
    r"mandib|lower.?jaw|\bjaw\b|dentary|\btooth\b|\bteeth\b|\bmolar|maxilla|antler|\bhorns?\b|unterkiefer|mâchoire",
    re.I,
)
SKULL = re.compile(
    r"skull|crani|crâne|schädel|schedel|cráneo|craneo|czaszka|teschio|kranie|kallo|череп|caveira|crânio",
    re.I,
)
# The tag NoAI forbids programs that generate new content, by the terms of Sketchfab, and ours only names skulls. A maker who turns down learning machines in words is left alone.
UNWILLING = re.compile(
    r"(not?|never|without|forbid\w*|prohibit\w*)\b[^.]{0,60}(machine.?learning|deep.?learning|neural net|ai.?training|training (an? |of )?ai)",
    re.I,
)
# Skulls that no animal ever had.
MADE = re.compile(
    r"created.?with.?ai|ai.?generated|generated (with|by|using)[^.]{0,30}\bai\b|created with ai|meshy|\bai toolkit|tripo ?(3d|ai)|hyper3d|mesha ai|\brodin\b|ai mesh generation",
    re.I,
)
# What people call animals when they mean the common one.
PLAIN = {
    "cat": "Felis catus", "dog": "Canis familiaris", "horse": "Equus caballus", "cow": "Bos taurus", "bull": "Bos taurus", "pig": "Sus domesticus", "sheep": "Ovis aries", "ram": "Ovis aries", "goat": "Capra hircus",
    "wild boar": "Sus scrofa", "roe deer": "Capreolus capreolus", "badger": "", "otter": "", "raccoon": "Procyon lotor", "coyote": "Canis latrans", "wolf": "Canis lupus", "polar bear": "Ursus maritimus", "black bear": "Ursus americanus",
    "red fox": "Vulpes vulpes", "bobcat": "Lynx rufus", "white-tailed deer": "Odocoileus virginianus", "whitetail deer": "Odocoileus virginianus", "opossum": "Didelphis virginiana", "muskrat": "Ondatra zibethicus", "nutria": "Myocastor coypus", "coypu": "Myocastor coypus",
    "moose": "Alces alces", "reindeer": "Rangifer tarandus", "caribou": "Rangifer tarandus", "lion": "Panthera leo", "tiger": "Panthera tigris", "cougar": "Puma concolor", "puma": "Puma concolor", "mountain lion": "Puma concolor", "walrus": "Odobenus rosmarus",
}  # fmt: skip


# Farm animals and pets written as a form of their wild ancestor.
TAME = {
    r"Capra (aegagrus )?hircus": "Capra hircus", r"Canis (lupus )?familiaris": "Canis familiaris", r"Ovis (orientalis |gmelini )?aries": "Ovis aries", r"Sus (scrofa )?domestic(us|a)": "Sus domesticus",
    r"Equus (ferus )?caballus": "Equus caballus", r"Felis (silvestris )?catus": "Felis catus", r"Bos (primigenius )?taurus": "Bos taurus", r"Mustela (putorius )?furo": "Mustela furo",
}  # fmt: skip


def species_of(m, known, english):
    """A scientific name anywhere, or else an English one in the title. Two different animals mean a group, which has none."""
    title, words = m["name"], " ".join([m["name"], m["description"] or "", *m["tags"]])
    for old, new in TAME.items():
        title, words = (re.sub(old, new, x, flags=re.I) for x in (title, words))
    found = {
        known[k]
        for k in re.findall(r"(?=\b([A-Z][a-z]+ [a-z]{3,})\b)", words.replace("_", " "))
        if k in known
    }
    first = {
        known[k]
        for k in re.findall(r"(?=\b([A-Z][a-z]+ [a-z]{3,})\b)", title.replace("_", " "))
        if k in known
    }
    if len(first or found) == 1:
        return next(iter(first or found)), "scientific"
    if first or found:
        return "", "several"
    said, plain, at = re.findall(r"[a-z'-]+", title.lower().replace("_", " ")), {}, 0
    while at < len(said):  # the longest name that starts here, then go on behind it
        size = next((n for n in range(5, 0, -1) if " ".join(said[at : at + n]) in english), 0)
        if size:
            plain[" ".join(said[at : at + size])] = english[" ".join(said[at : at + size])]
        at += max(size, 1)
    names = set(plain.values()) - {""}
    return (names.pop(), "English") if len(names) == 1 else ("", "several" if names else "")


def count():
    from skullid.species import world

    rows = [r for r in csv.DictReader(open("scratch/E019/data/mdd.csv")) if r["extinct"] != "1"]
    known = {r["sciName"].replace("_", " "): r["sciName"].replace("_", " ") for r in rows}
    known |= {k: v[0] for k, v in world().items()} | {
        "Neovison vison": "Neogale vison",
        "Martes pennanti": "Pekania pennanti",
    }
    times, english = Counter(), {}
    for r in rows:
        for k in {r["mainCommonName"], *r["otherCommonNames"].split("|")} - {""}:
            times[k.lower()] += 1
            english[k.lower()] = r["sciName"].replace("_", " ")
    english = {k: v for k, v in english.items() if times[k] == 1} | PLAIN
    ours, out, left = {v[0] for v in world().values()}, [], Counter()
    for m in map(json.loads, (OUT / "sketchfab.jsonl").open()):
        title, words = m["name"], " ".join([m["name"], m["description"] or "", *m["tags"]])
        why = (
            "the maker forbids learning" if UNWILLING.search(words)
            else "made by a program" if MADE.search(words)
            else "the owner's private test" if m["user"] == "rasmus_allesoee"
            else "not a natural skull" if NOT.search(title)
            else "a part" if PART.search(title) and not SKULL.search(title)
            else "no word of a skull" if not SKULL.search(words)
            else ""
        )  # fmt: skip
        name, how = species_of(m, known, english)
        why = why or ("" if name else "several animals" if how == "several" else "no species")
        left[why or "kept"] += 1
        out.append(
            dict(
                uid=m["uid"],
                species=name,
                how=how,
                left_out=why,
                ours=int(name in ours),
                user=m["user"],
                licence=(m["license"] or {}).get("label"),
                megabytes=round(((m["size"] or {}).get("size") or 0) / 1e6, 1),
                title=title.replace("\n", " ")[:90],
            )
        )
    with open("results/E019/models3d.csv", "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(sorted(out, key=lambda r: (r["left_out"], r["species"], r["uid"])))
    good = [r for r in out if not r["left_out"]]
    each = defaultdict(list)
    for r in good:
        each[r["species"]].append(r)
    print(dict(left))
    print(
        len(good),
        "models of",
        len(each),
        "species,",
        sum(k in ours for k in each),
        "of them on our list,",
        sum(len(v) >= 3 for v in each.values()),
        "with three or more,",
        round(sum(r["megabytes"] for r in good) / 1000),
        "GB",
    )
    print(sorted(((len(v), k) for k, v in each.items()), reverse=True)[:40])
    print("not on our list", sorted(k for k in each if k not in ours))


if __name__ == "__main__":
    count() if "count" in sys.argv else main()
