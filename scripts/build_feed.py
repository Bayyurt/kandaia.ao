#!/usr/bin/env python3
"""Build feed.xml (RSS 2.0) with newsletter editions and blog posts.

Reads titles, descriptions and dates from the published pages, so it can be re-run after
each new edition or post:  python scripts/build_feed.py
Newsletter items use the Portuguese edition, except early editions that exist only in English.
"""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://kandaia.ao"


def meta(text: str, name: str) -> str:
    m = re.search(r'<meta name="' + name + r'" content="([^"]*)"', text)
    return html.unescape(m.group(1)) if m else ""


def title_of(text: str) -> str:
    m = re.search(r"<title>(.*?)</title>", text, re.S)
    t = html.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else ""
    return re.sub(r"\s*·\s*Kanda IA$", "", t)


def ld_date(text: str, key: str) -> str:
    m = re.search(r'"' + key + r'":\s*"(\d{4}-\d{2}-\d{2})', text)
    return m.group(1) if m else ""


def items() -> list[dict]:
    out = []
    for d in sorted((ROOT / "newsletter").iterdir()):
        if not (d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name)):
            continue
        page = d / "index.html"
        text = page.read_text(encoding="utf-8")
        lang = re.search(r'<html[^>]*\blang="([^"]+)"', text)
        out.append({
            "title": title_of(text),
            "link": f"{SITE}/newsletter/{d.name}/",
            "description": meta(text, "description"),
            "date": ld_date(text, "datePublished") or d.name,
            "category": "AI Newsletter by Kanda IA",
            "lang": "en" if lang and lang.group(1).startswith("en") else "pt-AO",
        })
    for d in sorted((ROOT / "blog").iterdir()):
        page = d / "index.html"
        if not (d.is_dir() and page.is_file()):
            continue
        text = page.read_text(encoding="utf-8")
        out.append({
            "title": title_of(text),
            "link": f"{SITE}/blog/{d.name}/",
            "description": meta(text, "description"),
            "date": ld_date(text, "datePublished") or ld_date(text, "dateModified"),
            "category": "Blog Kanda IA",
            "lang": "pt-AO",
        })
    out.sort(key=lambda i: (i["date"], i["link"]), reverse=True)
    return out


def rfc822(day: str) -> str:
    dt = datetime.strptime(day, "%Y-%m-%d").replace(hour=7, tzinfo=timezone.utc)
    return format_datetime(dt)


def build() -> str:
    rows = items()
    latest = max((i["date"] for i in rows), default="2026-01-01")
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">',
        "<channel>",
        "<title>Kanda IA — Newsletter e blog</title>",
        f"<link>{SITE}/</link>",
        "<description>Edições da AI Newsletter by Kanda IA e artigos do blog da Kanda IA, comunidade de IA em Angola.</description>",
        "<language>pt-ao</language>",
        f'<atom:link href="{SITE}/feed.xml" rel="self" type="application/rss+xml"/>',
        f"<lastBuildDate>{rfc822(latest)}</lastBuildDate>",
    ]
    for i in rows:
        parts += [
            "<item>",
            f"<title>{html.escape(i['title'])}</title>",
            f"<link>{i['link']}</link>",
            f'<guid isPermaLink="true">{i["link"]}</guid>',
            f"<pubDate>{rfc822(i['date'])}</pubDate>",
            f"<description>{html.escape(i['description'])}</description>",
            f"<category>{html.escape(i['category'])}</category>",
            "</item>",
        ]
    parts += ["</channel>", "</rss>", ""]
    return "\n".join(parts)


if __name__ == "__main__":
    (ROOT / "feed.xml").write_text(build(), encoding="utf-8")
    print(f"feed.xml written with {len(items())} items")
