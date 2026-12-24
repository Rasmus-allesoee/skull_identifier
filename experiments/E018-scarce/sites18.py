"""Pages of small skull websites, read once each with a pause in between, and the pictures they show.

sites18.py crawl HOST START... [--under PREFIX] [--most N]  keeps the pages under data/raw/e018/sites
sites18.py list HOST  prints how many pictures there are and writes runs/E018/site-HOST.jsonl with the words around each
A site that turns away everybody or AI agents in robots.txt is never asked.
"""

import argparse
import html
import json
import re
import subprocess
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlparse

from skullaudit.robots import AGENT, Rules, text_of

ROOT = Path("data/raw/e018/sites")
PICTURE = re.compile(r"\.(jpe?g|png|webp|gif)(\?|$)", re.I)


class Page(HTMLParser):
    """Links and pictures, each picture with its own words and those just before and after it."""

    def __init__(self, url):
        super().__init__(convert_charrefs=True)
        self.url, self.links, self.pictures, self.words, self.title, self.where = url, [], [], [], "", []

    def handle_starttag(self, tag, some):
        self.where.append(tag)
        a = dict(some)
        for key in ("href", "src", "data-src", "data-original", "data-zoom-image", "data-large_image"):
            if a.get(key):
                try:
                    full = urldefrag(urljoin(self.url, a[key].strip()))[0]
                except ValueError:
                    continue
                if PICTURE.search(full):
                    self.pictures.append((full, len(self.words), a.get("alt") or a.get("title") or ""))
                elif key == "href":
                    self.links.append(full)

    def handle_data(self, data):
        if self.where and self.where[-1] in ("script", "style"):
            return
        if self.where and self.where[-1] == "title":
            self.title += data
        elif data.strip():
            self.words.append(" ".join(data.split()))

    def handle_endtag(self, tag):
        if self.where:
            self.where.pop()


def read(path, url):
    page = Page(url)
    page.feed(path.read_text(errors="replace"))
    return page


def place(host, url):
    p = urlparse(url)
    name = re.sub(r"[^\w.-]+", "_", p.path.strip("/") + ("_" + p.query if p.query else "")) or "index"
    return ROOT / host / (name[:180] + ".html")


def crawl(host, starts, under, most):
    rules = Rules(text_of(host, urlparse(starts[0]).scheme))
    book = ROOT / host / "pages.json"
    known = json.loads(book.read_text()) if book.exists() else {}
    todo, seen, new = list(starts), set(starts), 0
    while todo and new < most:
        url = todo.pop(0)
        path = place(host, url)
        if not path.exists():
            if not rules.may(url):
                print("not allowed", url)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            done = subprocess.run(["curl", "-sSL", "-m", "40", "-A", AGENT, "-w", "\n<!--status %{http_code}-->", url], capture_output=True)
            path.write_bytes(done.stdout)
            new += 1
            time.sleep(max(rules.wait, 1.0))
        known[path.name] = url
        for link in read(path, url).links:
            p = urlparse(link)
            if p.netloc == host and re.search(under, p.path + "?" + p.query) and link not in seen:
                seen.add(link)
                todo.append(link)
    book.write_text(json.dumps(known, indent=0))
    print(host, len(known), "pages", len(todo), "left")


def pictures(host):
    known = json.loads((ROOT / host / "pages.json").read_text())
    for name, url in known.items():
        page = read(ROOT / host / name, url)
        for full, at, alt in page.pictures:
            yield dict(host=host, page=url, title=html.unescape(page.title).strip(), url=full, alt=alt,
                       before=" ".join(page.words[max(at - 6, 0) : at])[-300:], after=" ".join(page.words[at : at + 6])[:300])  # fmt: skip


if __name__ == "__main__":
    ask = argparse.ArgumentParser()
    ask.add_argument("mode")
    ask.add_argument("host")
    ask.add_argument("starts", nargs="*")
    ask.add_argument("--under", default=".")
    ask.add_argument("--most", type=int, default=400)
    a = ask.parse_args()
    if a.mode == "crawl":
        crawl(a.host, a.starts, a.under, a.most)
    found = {r["url"]: r for r in pictures(a.host)}
    Path(f"runs/E018/site-{a.host}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in found.values()))
    print(a.host, len(found), "pictures")
