#!/usr/bin/env python3
"""Fetch transport headlines from Google News and save them to news.json.
Run automatically by GitHub Actions (see .github/workflows/update-news.yml).
To change the topics, edit FEEDS below. Keep the first word (News, Malaysia, Research)
the same as the "cat" names used in LIVE_FEEDS in index.html."""
import datetime as dt
import email.utils
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

FEEDS = [
    ("News", "urban transport planning"),
    ("Malaysia", "public transport Malaysia"),
    ("Research", "transportation research study"),
]
PER_FEED = 6
OUT = "news.json"


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (course-site news updater)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def parse(xml_bytes, cat):
    out = []
    for it in ET.fromstring(xml_bytes).iter("item"):
        title = html.unescape((it.findtext("title") or "").strip())
        link = (it.findtext("link") or "").strip()
        if not title or not link:
            continue
        src_el = it.find("source")
        src = (src_el.text or "").strip() if src_el is not None else ""
        m = re.match(r"^(.*) - ([^-]+)$", title)
        if m:
            title, src = m.group(1).strip(), (src or m.group(2).strip())
        try:
            d = email.utils.parsedate_to_datetime(it.findtext("pubDate")).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except Exception:
            d = ""
        out.append({"cat": cat, "t": title, "src": src or "Google News", "d": d, "u": link, "img": ""})
    return out


def main():
    items, seen = [], set()
    for cat, q in FEEDS:
        url = "https://news.google.com/rss/search?q=" + urllib.parse.quote(q + " when:14d") + "&hl=en-MY&gl=MY&ceid=MY:en"
        try:
            found = parse(get(url), cat)
        except Exception as e:
            print("feed failed:", cat, e, file=sys.stderr)
            continue
        n = 0
        for it in found:
            key = it["t"].lower()
            if key in seen:
                continue
            seen.add(key)
            items.append(it)
            n += 1
            if n >= PER_FEED:
                break
    if not items:
        print("No headlines fetched, keeping the old news.json")
        return 0
    old = None
    if os.path.exists(OUT):
        try:
            old = json.load(open(OUT, encoding="utf-8")).get("items")
        except Exception:
            pass
    if old == items:
        print("No change")
        return 0
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"updated": stamp, "items": items}, f, ensure_ascii=False, indent=1)
    print("Saved", len(items), "headlines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
