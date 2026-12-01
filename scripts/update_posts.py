"""Refresh the Substack cards on index.html from the Substack RSS feed.

Run by .github/workflows/substack.yml once a day. Replaces everything between
<!-- SUBSTACK:START --> and <!-- SUBSTACK:END --> with the latest 4 posts.
If the feed cannot be read or has no posts, the page is left unchanged.
"""
import html
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://andronikimenelaou.substack.com/feed"
PAGE = "index.html"
COUNT = 4


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (site refresh)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def text(el, tag):
    found = el.find(tag)
    return (found.text or "").strip() if found is not None else ""


def card(item):
    title = html.escape(text(item, "title"))
    link = html.escape(text(item, "link"), quote=True)
    desc = re.sub(r"<[^>]+>", "", text(item, "description"))
    desc = html.escape(html.unescape(desc).strip())
    try:
        when = parsedate_to_datetime(text(item, "pubDate")).strftime("%B %Y")
    except Exception:
        when = ""
    enc = item.find("enclosure")
    img = enc.get("url") if enc is not None else ""
    style = f' style="background-image: url(\'{html.escape(img, quote=True)}\')"' if img else ""
    cls = "poster img" if img else "poster p1"
    return (
        f'      <a class="card tcard" href="{link}" target="_blank" rel="noopener" style="text-decoration:none">\n'
        f'        <div class="{cls}"{style}><span class="shade"></span><span class="k">{when}</span><span>{title}</span></div>\n'
        f"        <p>{desc}</p>\n"
        f"      </a>"
    )


def main():
    try:
        root = ET.fromstring(fetch(FEED))
    except Exception as e:
        print(f"Feed not readable, page left unchanged: {e}")
        return 0
    items = root.findall("./channel/item")[:COUNT]
    if not items:
        print("No posts in feed, page left unchanged")
        return 0
    block = "    <!-- SUBSTACK:START -->\n    <div class=\"grid2\">\n" + "\n".join(card(i) for i in items) + "\n    </div>\n    <!-- SUBSTACK:END -->"
    page = open(PAGE, encoding="utf-8").read()
    new, n = re.subn(r"    <!-- SUBSTACK:START -->.*?<!-- SUBSTACK:END -->", lambda m: block, page, flags=re.S)
    if n != 1:
        print("Markers not found, page left unchanged")
        return 1
    if new != page:
        open(PAGE, "w", encoding="utf-8").write(new)
        print(f"Updated {len(items)} posts")
    else:
        print("No change")
    return 0


if __name__ == "__main__":
    sys.exit(main())
