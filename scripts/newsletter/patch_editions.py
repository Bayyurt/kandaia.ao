#!/usr/bin/env python3
"""One-off, idempotent patch for existing newsletter edition pages.

Adds the inline signup block near the end of each edition, a "Subscrever" link near the top,
loads assets/signup-capture.js, switches the edition JSON-LD from Article to NewsArticle,
and links the RSS feed. Safe to run again: pages that already have a change are left alone.

    python scripts/newsletter/patch_editions.py [--check]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edition_signup import CAPTURE_SCRIPT, MARKER, STYLE, signup_block, top_link  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
FEED_LINK = '<link rel="alternate" type="application/rss+xml" title="Kanda IA — Newsletter e blog" href="https://kandaia.ao/feed.xml">'


def edition_pages() -> list[Path]:
    pages = []
    for d in sorted((REPO_ROOT / "newsletter").iterdir()):
        if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name):
            for p in (d / "index.html", d / "en" / "index.html"):
                if p.is_file():
                    pages.append(p)
    return pages


def page_mode(text: str) -> str:
    if 'lang="pt"' in text and 'lang="en"' in text and "data-lang" in text:
        return "bi"
    lang = re.search(r'<html[^>]*\blang="([^"]+)"', text)
    return "en-only" if lang and lang.group(1).lower().startswith("en") else "pt-only"


def page_path(path: Path) -> str:
    rel = path.parent.relative_to(REPO_ROOT).as_posix()
    return f"/{rel}/"


def patch(text: str, path: Path) -> tuple[str, list[str]]:
    changes: list[str] = []
    mode = page_mode(text)

    if MARKER not in text:
        fi = text.rfind("<footer")
        if fi < 0:
            raise RuntimeError(f"{path}: no <footer> to place the signup block before")
        text = text[:fi] + signup_block(page_path(path), mode) + "\n" + text[fi:]
        changes.append("signup")

    sm = re.search(r'<style id="kanda-ed-signup-css">.*?</style>', text, re.S)
    if sm and sm.group(0) != STYLE:
        text = text[: sm.start()] + STYLE + text[sm.end():]
        changes.append("style")

    if 'href="#subscrever"' not in text:
        link = top_link(mode)
        m = re.search(r'<a class="ba" href="https://kandaia\.ao/newsletter/">.*?</a>', text, re.S)
        if m:
            text = text[: m.end()] + link + text[m.end():]
        else:
            h = text.find("</header>")
            if h >= 0:
                text = text[:h] + link + text[h:]
            else:
                b = re.search(r"<body[^>]*>", text)
                text = text[: b.end()] + link + text[b.end():]
        changes.append("toplink")

    if "signup-capture.js" not in text and "/assets/signup.js" in text:
        m = re.search(r'<script src="/assets/signup\.js\?v=7" defer>', text)
        if not m:
            raise RuntimeError(f"{path}: signup.js tag not found")
        text = text[: m.start()] + CAPTURE_SCRIPT + text[m.start():]
        changes.append("capture")

    new_text, n = re.subn(r'(<script type="application/ld\+json">\s*\{\s*"@context":\s*"https://schema\.org",\s*)"@type":\s*"Article"', r'\1"@type":"NewsArticle"', text)
    if n:
        text = new_text
        changes.append("newsarticle")

    if 'application/rss+xml' not in text:
        text = text.replace("</head>", FEED_LINK + "</head>", 1)
        changes.append("feedlink")
    return text, changes


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="Report pending changes without writing")
    args = ap.parse_args()
    pages = edition_pages()
    pending = 0
    for p in pages:
        text = p.read_text(encoding="utf-8")
        new, changes = patch(text, p)
        if changes:
            pending += 1
            if not args.check:
                p.write_text(new, encoding="utf-8")
        print(p.relative_to(REPO_ROOT), page_mode(text), ",".join(changes) or "ok")
    print(f"{len(pages)} edition pages, {pending} {'pending' if args.check else 'changed'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
