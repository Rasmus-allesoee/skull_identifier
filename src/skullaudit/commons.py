"""List the museum photographs that Wikimedia Commons holds, one cached page at a time.

Naturalis gave its CC0 photographs to Commons under names such as
"Naturalis Biodiversity Center - RMNH.MAM.20326 pal - Mustela putorius Berkeley - skull.jpeg". Its own
server asks AI agents to stay away, so Commons is where we read them.
"""

import gzip
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode

from skullbench.photos import CONTACT

API = "https://commons.wikimedia.org/w/api.php"
ORIGINALS = "https://upload.wikimedia.org/wikipedia/commons/"
PREPARED = "https://thumb.wikimedia.org/wikipedia/commons/thumb/"
WIDTHS = (1280, 960, 500)  # sizes that Commons keeps ready
TITLE = re.compile(
    r"Naturalis Biodiversity Center - (?P<number>(?:RMNH|ZMA)\.MAM\.[\w.]+?)[ _](?P<view>[a-z]+\d*)"
    r" - (?P<name>.+?) - (?P<part>[^-]+)\.jpe?g$",
    re.I,
)


def ask(query, tries=5):
    url = API + "?" + urlencode(query | dict(format="json", maxlag=5))
    for n in range(tries):
        done = subprocess.run(
            ["curl", "-sS", "-m", "60", "-A", CONTACT, url], capture_output=True
        )
        try:
            found = json.loads(done.stdout)
            if "error" not in found:
                return found
        except json.JSONDecodeError:
            pass
        time.sleep(5 * (n + 1))
    raise RuntimeError("Commons did not answer")


def listing(root, stem, start, fetch=False):
    """Every file whose name starts so, as (title, address of a prepared smaller version)."""
    more, n = {}, 1
    while True:
        path = Path(root) / f"{stem}-{n}.json.gz"
        if path.exists():
            found = json.loads(gzip.decompress(path.read_bytes()))
        elif fetch:
            asked = dict(action="query", list="allimages", aiprefix=start, ailimit=500)
            asked |= dict(aiprop="url|size")
            found = ask(asked | more)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(gzip.compress(json.dumps(found).encode(), mtime=0))
            time.sleep(1)
        else:
            raise FileNotFoundError(path)
        for p in found["query"]["allimages"]:
            yield p["title"], smaller(p["url"].split("?")[0], p["width"])
        more = found.get("continue")
        if not more:
            return
        n += 1


def smaller(url, width):
    """The widest prepared size below the original. Commons turns away bots that ask for originals."""
    fit = [w for w in WIDTHS if w < width]
    if not fit:
        return url
    name = url.rsplit("/", 1)[1]
    return url.replace(ORIGINALS, PREPARED) + f"/{fit[0]}px-{name}"


def parts(title):
    """Museum number, view, name and part of the body, or None for other titles."""
    found = TITLE.search(title.replace("_", " "))
    return found and found.groupdict()
