"""What a website allows, read from its robots.txt before anything else is asked of it.

A site that turns away everybody, names our kind of agent or asks that its pictures train no model is left alone.
"""

import re
import subprocess
from urllib.robotparser import RobotFileParser

AGENT = "skull-identifier-research/0.1 (open-source hobby research)"
NAMED = ("ClaudeBot", "Claude-User", "Claude-Web", "anthropic-ai")
# Picture hosts that serve one site. Its own wishes count for them too.
OWNERS = (
    (r"(^|\.)ebay(img|static)\.com$", "www.ebay.co.uk"),
    (r"(^|\.)pinimg\.com$", "www.pinterest.com"),
    (r"(^|\.)media\.tumblr\.com$", "www.tumblr.com"),
    (r"(^|\.)etsystatic\.com$", "www.etsy.com"),
    (r"(^|\.)redd\.it$|(^|\.)redditmedia\.com$", "www.reddit.com"),
    (r"(^|\.)observation\.org$|(^|\.)waarneming\.nl$", "observation.org"),
    (r"^medialib\.naturalis\.nl$", "medialib.naturalis.nl"),
)


def text_of(host, scheme="https"):
    """The file as text, or an empty text when there is none. None when the host does not answer."""
    done = subprocess.run(
        ["curl", "-sSL", "-m", "20", "-A", AGENT, "-w", "\n#status %{http_code}", f"{scheme}://{host}/robots.txt"],
        capture_output=True,
    )  # fmt: skip
    text = done.stdout.decode(errors="replace")
    status = text.rsplit("#status ", 1)[-1][:3] if "#status " in text else "000"
    if status == "000":
        return None
    page = "<html" in text[:600].lower() or "<!doctype" in text[:200].lower()
    return "" if status != "200" or page else text


class Rules:
    """may(address) and wait, the seconds between two requests."""

    def __init__(self, text):
        self.text = text or ""
        self.book = RobotFileParser()
        self.book.parse(self.text.splitlines())
        self.training = bool(
            re.search(r"^\s*content-signal:.*ai-train\s*=\s*no", self.text, re.I | re.M)
        )
        self.named = [a for a in NAMED if a.lower() in self.text.lower()]
        self.wait = float(self.book.crawl_delay("*") or 0) if self.text else 0.0

    def may(self, url):
        if not self.text:
            return True
        return not self.training and all(
            self.book.can_fetch(a, url) for a in ("*", *self.named)
        )


def owner(host):
    """The site behind a picture host, or None."""
    return next((site for pattern, site in OWNERS if re.search(pattern, host)), None)
