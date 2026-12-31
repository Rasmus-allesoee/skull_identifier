"""Fetch photographs in bulk on a machine with a good line, and find them again afterwards.

iNaturalist serves openly licensed photographs from a public archive and the rest from its own
server, which allows five gigabytes an hour. The second kind therefore passes a brake.
"""

import io
import tarfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOSTS = dict(
    open="https://inaturalist-open-data.s3.amazonaws.com/photos/{id}/{size}.{ext}",
    own="https://static.inaturalist.org/photos/{id}/{size}.{ext}",
)
PER_SECOND = dict(
    open=20e6, own=1.2e6, commons=2e6
)  # bytes, below five gigabytes an hour for own
AGENT = "skull-identifier-research/0.1 (open-source hobby research)"
# Commons asks bots for a way to reach them. The owner allowed this address there and nowhere else.
CONTACT = "skull-identifier/0.1 (https://github.com/Rasmus-allesoee/skull_identifier)"


class Brake:
    """Waits until the bytes sent so far fit under a steady rate."""

    def __init__(self, rate):
        self.rate, self.start, self.sent, self.lock = rate, time.time(), 0, threading.Lock()

    def __call__(self, size):
        with self.lock:
            self.sent += size
            late = self.sent / self.rate - (time.time() - self.start)
        if late > 0:
            time.sleep(min(late, 60))


def split(url):
    """Parts of a photo address, small enough to list hundreds of thousands of them."""
    head, last = url.split("?")[0].rsplit("/", 1)
    number = head.rsplit("/", 1)[1]
    return number, last.rsplit(".", 1)[1], "open" if "open-data" in url else "own"


class Gate:
    """Holds back every thread when a server asks for a pause, and spaces out requests."""

    def __init__(self, gap=0.0):
        self.gap, self.free, self.lock = gap, 0.0, threading.Lock()

    def __call__(self):
        with self.lock:
            now = time.time()
            start = max(now, self.free)
            self.free = start + self.gap
        if start > now:
            time.sleep(start - now)

    def shut(self, seconds):
        with self.lock:
            self.free = max(self.free, time.time() + seconds)


def patience(answer, most=1800):
    """Seconds that a server asks us to wait. A minute when it does not say."""
    try:
        return min(max(float(answer.headers.get("retry-after", 60)), 1), most)
    except ValueError:
        return 60


def fetch(rows, size, work=None, threads=32, tries=3, gap=0.0):
    """Yield (row, result) as photographs arrive. A photograph that fails gives None.

    rows hold id, ext and host, or a whole url. work makes the bytes smaller on the same thread.
    When a server answers that it is too much, everybody waits as long as it asks.
    """
    import requests

    brakes = {k: Brake(v) for k, v in PER_SECOND.items()}
    gates = {k: Gate(gap) for k in PER_SECOND}
    local = threading.local()

    def one(r):
        if not hasattr(local, "web"):
            local.web = requests.Session()
        host = r.get("host") or "commons"
        agent = {"User-Agent": CONTACT if host == "commons" else AGENT}
        url = r.get("url") or HOSTS[host].format(id=r["id"], size=size, ext=r["ext"])
        for n in range(tries):
            gates[host]()
            try:
                got = local.web.get(url, timeout=30, headers=agent)
                if got.status_code == 200:
                    brakes[host](len(got.content))
                    return r, work(r, got.content) if work else got.content
                if got.status_code in (403, 404, 410):
                    return r, None
                if got.status_code in (429, 503):
                    gates[host].shut(patience(got))
                    continue
            except (requests.RequestException, OSError, ValueError):
                pass
            time.sleep(2 * (n + 1))
        return r, None

    with ThreadPoolExecutor(threads) as pool:
        for start in range(0, len(rows), 2000):  # results never pile up in memory
            yield from pool.map(one, rows[start : start + 2000])


class Shards:
    """Writes files into tar archives of a limited size."""

    def __init__(self, stem, most=900e6):
        self.stem, self.most, self.n, self.size, self.tar = Path(stem), most, 0, 0, None

    def add(self, name, data):
        if self.tar is None or self.size > self.most:
            self.close()
            self.tar = tarfile.open(f"{self.stem}-{self.n}.tar", "w")
            self.n, self.size = self.n + 1, 0
        info = tarfile.TarInfo(name)
        info.size = len(data)
        self.tar.addfile(info, io.BytesIO(data))
        self.size += len(data)

    def close(self):
        if self.tar:
            self.tar.close()
            self.tar = None


# Kaggle unpacks every .tar of a dataset, and loose outlines are not found again. The same archive called .pack is left alone.
PACKED = (".tar", ".pack")


def index(root):
    """{file name: (path, offset, size)} for photographs in archives or unpacked below root."""
    found = {}
    for path in sorted(p for p in Path(root).rglob("*") if p.suffix in PACKED):
        with tarfile.open(path) as tar:
            found |= {m.name: (str(path), m.offset_data, m.size) for m in tar if m.isfile()}
    for path in Path(root).rglob("*.jpg"):
        found[f"{path.parent.name}/{path.name}"] = (str(path), 0, path.stat().st_size)
    return found


def read(place):
    path, offset, size = place
    with open(path, "rb") as f:
        f.seek(offset)
        return f.read(size)


def nearby(root, place, threads=24):
    """Copy every archive and loose photograph to the machine's own disk, where random reads are quick.

    Loose files come one request at a time over the network, so many threads save minutes.
    """
    import shutil

    place = Path(place)
    paths = [p for p in Path(root).rglob("*") if p.suffix in (*PACKED, ".jpg")]

    def copy(path):
        target = place / path.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)

    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(copy, paths))
    return place
