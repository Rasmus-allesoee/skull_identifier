"""What a robots.txt asks of us, and which site stands behind a picture host."""

from skullaudit.robots import Rules, owner


def test_everyone_or_us():
    assert Rules("").may("https://a.org/x.jpg")
    assert not Rules("User-agent: *\nDisallow: /").may("https://a.org/x.jpg")
    assert not Rules("User-agent: ClaudeBot\nDisallow: /").may("https://a.org/x.jpg")
    assert Rules("User-agent: OtherBot\nDisallow: /").may("https://a.org/x.jpg")
    assert not Rules("User-agent: *\nDisallow: /private").may("https://a.org/private/x.jpg")


def test_training_can_be_refused_alone():
    assert not Rules("Content-Signal: search=yes,ai-train=no\nUser-agent: *\nAllow: /").may(
        "https://a.org/x.jpg"
    )
    assert Rules("Content-Signal: ai-train=yes\nUser-agent: *\nAllow: /").may(
        "https://a.org/x.jpg"
    )


def test_waiting_time_and_owner():
    assert Rules("User-agent: *\nCrawl-delay: 8").wait == 8
    assert owner("thumbs.ebaystatic.com") == owner("i.ebayimg.com") == "www.ebay.co.uk"
    assert owner("live.staticflickr.com") is None
