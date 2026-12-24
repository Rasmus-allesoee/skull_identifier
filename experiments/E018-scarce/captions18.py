"""Leads among the captions of the open web, by animal, with toys, clothes and drawings set aside.

captions18.py [show] counts the leads of every part that is back. web18.py makes the table for the download.
"""

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

from skullaudit.words import NAMES, SKULL
from skullbench.common import digest

SCARCE = ("Mustela erminea", "Neogale frenata", "Mustela nivalis", "Mustela putorius", "Martes foina", "Martes martes",
          "Sciurus vulgaris", "Talpa europaea", "Erinaceus europaeus")  # fmt: skip
# Things with a skull on them, and pictures of no real skull.
NOT = re.compile(
    r"t-?shirt|hoodie|sweat|\bcap\b|\bcaps\b|beanie|\bhats?\b|scarf|earring|necklace|pendant|bracelet|\bring\b|rings\b|tattoo|vector|clip ?art|"
    r"illustration|drawing|sticker|decal|poster|canvas|\bmug\b|pillow|blanket|legging|dress\b|halloween|sugar skull|costume|\bmask\b|wallpaper|cartoon|"
    r"logo|\bpatch\b|embroider|fabric|crochet|knit|leather|wallet|\bbag\b|phone case|iphone|figurine|statue|resin|silver|gold\b|brass|bronze|"
    r"3d print|printable|stl\b|svg|png\b|coloring|painting|\bprint\b|skull ?candy|motorcycle|jeans|boots|sneaker|socks|apparel|jewel|charm|"
    r"tapestry|curtain|rug\b|ornament|sculpture|candle|\bvape|guitar|album|band\b|game|lego|minecraft|taupe|dr\.? ?martens|human skull|dinosaur|"
    r"fossil|x-?ray|\bmri\b|surgery|fracture|anatomy of the human|base ?ball|football",
    re.I,
)
PATTERNS = {k: re.compile(v, re.I) for k, v in NAMES.items()}
WORD = re.compile(SKULL, re.I)


def leads():
    seen = {}
    for path in sorted(Path("runs/E018").glob("captions-?/captions.jsonl")):
        for line in path.open():
            r = json.loads(line)
            if "error" in r or r["url"] in seen:
                continue
            text = r["text"]
            if NOT.search(text) or not r["url"].startswith("http"):
                continue
            names = [k for k, p in PATTERNS.items() if p.search(text)]
            seen[r["url"]] = r | dict(name=names[0] if names else "", spoken=bool(WORD.search(text)))
    return list(seen.values())


if __name__ == "__main__":
    found = leads()
    count, spoken = Counter(r["name"] for r in found), Counter(r["name"] for r in found if r["spoken"])
    for k, n in count.most_common():
        print(f"{k:28} {n:6} leads {spoken[k]:6} say skull")
    print(len(found))
    if "show" in sys.argv:
        some = defaultdict(list)
        for r in found:
            some[r["name"]].append(r)
        for k in SCARCE:
            for r in sorted(some[k], key=lambda r: digest(r["url"]))[:14]:
                print(k[:14], "|", r["text"][:100].replace("\n", " "), "|", r["seen"][:60], "|", urlparse(r["url"]).netloc)
