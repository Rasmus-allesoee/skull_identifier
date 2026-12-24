"""The table that teaches after E018: everything of E017, new skulls from museums that taught before, and the spent tests as check rows.

teach18.py [more]. Writes runs/E018/upload/full/full.csv. With more it first locks the second batch of teachers, mostly stoats from Vancouver, and packs their
crops. A run with the setting everyone lets the check rows teach as well.
"""

import io
import json
import sys
import tarfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "E017-tuning"))
from lock18 import TEACHERS, cut  # noqa: E402
from teach17 import KEYS, SAME, ranks  # noqa: E402

from skullbench import sets  # noqa: E402
from skullbench.common import digest, rows, write  # noqa: E402
from skullbench.photos import index  # noqa: E402

OUT = Path("runs/E018/upload/full")
OWN = {"Mustela frenata": "Neogale frenata", "Mustela vison": "Neogale vison"}

MORE = "scarce-teachers-v2"


def more(known):
    """Lock what passed the eye in the second batch. Species whose genus never taught are left out, since their family is unknown here."""
    crops, about = index("runs/E018/crops-third"), {r["id"]: r for r in rows("runs/E018/third.csv")}
    genera = {k.split()[0] for k in known}
    records, images, seen = [], {}, set()
    for v in json.loads(Path("runs/E018/third-verdicts.json").read_text()):
        r = about[v["id"]]
        label = OWN.get(r["label"], r["label"])
        if v["verdict"] != "keep" or label.split()[0] not in genera or (r["record"], v["view"]) in seen:
            continue
        seen.add((r["record"], v["view"]))
        key = f"18-m{len(records) + 1:04}{v['view'][0]}"
        images[key] = cut(crops[f"web/{r['id']}.jpg"], "")
        records.append(dict(key=key, label=label, view=v["view"], quality="clear", source=r["source"], collection=r["source"], kind="museum", url=r["url"],
                            date=r["date"], id=r["id"], record=digest(r["record"])[:12], finder=digest(r["number"])[:12], pixels=digest(images[key].tobytes())))  # fmt: skip
    print(len(records), sets.save_photos(MORE, records, images), Counter((r["label"], r["view"]) for r in records).most_common(8))
    folder = Path("runs/E018/upload/fresh2")
    folder.mkdir(parents=True, exist_ok=True)
    with tarfile.open(folder / "fresh2.tar", "w") as tar:
        for r in records:
            held = io.BytesIO()
            images[r["key"]].thumbnail((900, 900))
            images[r["key"]].save(held, "JPEG", quality=92)
            info = tarfile.TarInfo(f"fresh/{digest(r['id'])[:16]}.jpg")
            info.size = len(held.getvalue())
            held.seek(0)
            tar.addfile(info, held)


if __name__ == "__main__":
    table, find = rows("runs/E018/upload/gap/gap.csv"), ranks()
    known = {r["label"]: (r["genus"], r["family"]) for r in table}
    if "more" in sys.argv:
        more(known)
    homes = {g: f for g, f in known.values()}
    for r in [*sets.records_of(TEACHERS), *(sets.records_of(MORE) if (sets.ROOT / MORE).exists() else [])]:
        label = OWN.get(r["label"], SAME.get(r["label"], r["label"]))
        genus, family = known.get(label) or ((label.split()[0], homes[label.split()[0]]) if label.split()[0] in homes else find(label))
        table.append(dict(name=f"fresh/{digest(r['id'])[:16]}.jpg", label=label, genus=genus, family=family, view=r["view"], world="museums",
                          who=r["finder"], trust="1.0", role="teach", reviewed="1"))  # fmt: skip
    if len({r["name"] for r in table}) != len(table):
        raise ValueError("A photograph teaches twice")
    OUT.mkdir(parents=True, exist_ok=True)
    write(OUT / "full.csv", [{k: r[k] for k in KEYS} for r in table])
    new = [r for r in table if r["name"].startswith("fresh/")]
    print(len(table), Counter(r["role"] for r in table), len(new), "new teachers", Counter(r["label"] for r in new).most_common(8))
