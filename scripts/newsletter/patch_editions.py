#!/usr/bin/env python3
"""Idempotent patch for all existing Kanda IA newsletter edition pages.

Applies and keeps in sync:
- inline signup block (#subscrever), top subscribe link, signup-capture.js, NewsArticle JSON-LD, RSS link
- unified Riso Mainframe shell: frontpage dot+grid bg + .riso-ambient, sticky 5-tab site header
  (header.top.kanda-site-top), Riso sticker PT | EN buttons (bilingual editions), and Riso clickables
- clean Riso-fication classes for the 7 legacy October editions (2026-10-02 .. 2026-10-19)

    python3 scripts/newsletter/patch_editions.py [--check]
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from edition_shell import (  # noqa: E402
    SHELL_CSS_TAG,
    SHELL_JS_TAG,
    edition_ambient_html,
    edition_header_html,
    extract_edition_num,
)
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


def page_lang(text: str, path: Path) -> str:
    if path.parent.name == "en":
        return "en"
    m = re.search(r'<html[^>]*\bdata-lang="([^"]+)"', text)
    if m and m.group(1).lower().startswith("en"):
        return "en"
    m2 = re.search(r'<html[^>]*\blang="([^"]+)"', text)
    if m2 and m2.group(1).lower().startswith("en"):
        return "en"
    return "pt"


def page_path(path: Path) -> str:
    rel = path.parent.relative_to(REPO_ROOT).as_posix()
    return f"/{rel}/"


def _add_body_classes(text: str, extra: list[str]) -> tuple[str, bool]:
    m = re.search(r"<body([^>]*)>", text)
    if not m:
        return text, False
    attrs = m.group(1)
    cm = re.search(r'\bclass="([^"]*)"', attrs)
    existing = cm.group(1).split() if cm else []
    needed = [c for c in extra if c not in existing]
    if not needed:
        return text, False
    merged = " ".join(existing + needed)
    if cm:
        new_attrs = attrs[: cm.start()] + f'class="{merged}"' + attrs[cm.end():]
    else:
        new_attrs = attrs + f' class="{merged}"'
    new_tag = f"<body{new_attrs}>"
    return text[: m.start()] + new_tag + text[m.end():], True


def patch(text: str, path: Path) -> tuple[str, list[str]]:
    changes: list[str] = []
    mode = page_mode(text)
    lang = page_lang(text, path)

    is_legacy_dark = mode != "bi" and ('class="scanlines"' in text or "--bg:#05050a" in text)
    is_legacy_ed1 = mode != "bi" and not is_legacy_dark and ('class="mast"' in text or "2026-10-02" in path.as_posix())

    # 1. Body classes
    body_classes = ["kanda-edition"]
    if is_legacy_dark:
        body_classes.append("kanda-legacy-dark")
    elif is_legacy_ed1:
        body_classes.append("kanda-legacy-ed1")
    new_text, body_changed = _add_body_classes(text, body_classes)
    if body_changed:
        text = new_text
        changes.append("bodycls")

    # 2. Inline signup block + style sync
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

    # 3. Extract any existing wx-strip so it renders inside header.top.kanda-site-top
    wx_html = ""
    wm = re.search(r'<p class="wx-strip"[^>]*>.*?</p>', text, re.S)
    if wm:
        wx_html = wm.group(0)

    # 4. Build target ambient + unified header + topbar
    ed_num = extract_edition_num(text)
    target_ambient = edition_ambient_html(ed_num)
    target_header = edition_header_html(mode, lang, wx_html)
    target_topbar = top_link(mode)

    # Check if header/ambient/topbar already match verbatim
    if mode == "bi":
        # Remove standalone wx-strip outside header if present
        body_idx = text.find("<body")
        before_body, after_body = text[:body_idx], text[body_idx:]
        desired_chunk = f"{target_ambient}\n{target_header}{target_topbar}"

        # Detect current chunk (skip link stays untouched)
        already_unified = (
            desired_chunk in after_body
            and after_body.count('class="riso-ambient"') == 1
            and after_body.count('class="wx-strip"') == (1 if wx_html else 0)
            and after_body.count('class="kanda-ed-topbar"') == 1
        )
        if not already_unified:
            # Strip old wx-strip, old riso-ambient, old kanda-ed-topbar
            after_body = re.sub(r'\s*<p class="wx-strip"[^>]*>.*?</p>\s*', "\n", after_body, flags=re.S)
            after_body = re.sub(r'<div class="riso-ambient" aria-hidden="true">.*?<div class="riso-ticks"></div></div></div>\s*', "", after_body, flags=re.S)
            after_body = re.sub(r'<div class="kanda-ed-topbar">.*?</div>\s*', "", after_body, flags=re.S)
            hm = re.search(r'<header class="top(?:\s+kanda-site-top)?">.*?</header>', after_body, re.S)
            if not hm:
                raise RuntimeError(f"{path}: expected <header class=\"top\"> on bilingual edition")
            after_body = after_body[: hm.start()] + desired_chunk + "\n" + after_body[hm.end():].lstrip("\n")
            text = before_body + after_body
            changes.append("shell")
    else:
        body_idx = text.find("<body")
        before_body, after_body = text[:body_idx], text[body_idx:]
        desired_chunk = f"{target_ambient}\n{target_header}{target_topbar}"
        already_unified = (
            desired_chunk in after_body
            and "background:#05050a" not in after_body
            and after_body.count('class="riso-ambient"') == 1
            and after_body.count('class="kanda-ed-topbar"') == 1
        )
        if not already_unified:
            # Remove old black top link bar
            after_body = re.sub(
                r'<div style="position:relative;z-index:9999;[^>]*background:#05050a[^>]*>.*?</div>\s*',
                "",
                after_body,
                flags=re.S,
            )
            after_body = re.sub(r'\s*<p class="wx-strip"[^>]*>.*?</p>\s*', "\n", after_body, flags=re.S)
            after_body = re.sub(r'<div class="riso-ambient" aria-hidden="true">.*?<div class="riso-ticks"></div></div></div>\s*', "", after_body, flags=re.S)
            after_body = re.sub(r'<header class="top kanda-site-top">.*?</header>', "", after_body, flags=re.S)
            after_body = re.sub(r'<div class="kanda-ed-topbar">.*?</div>\s*', "", after_body, flags=re.S)
            bm = re.search(r"<body[^>]*>", after_body)
            if not bm:
                raise RuntimeError(f"{path}: missing <body> tag")
            after_body = after_body[: bm.end()] + "\n" + desired_chunk + "\n" + after_body[bm.end():].lstrip("\n")
            text = before_body + after_body
            changes.append("shell")

    # 5. Update KandaAvatar.init chips target so floating #logo parks below sticky header
    old_init = "KandaAvatar.init({logo:'#logo',column:'.wrap'})"
    new_init = "KandaAvatar.init({logo:'#logo',chips:'header.kanda-site-top',column:'.wrap'})"
    if old_init in text:
        text = text.replace(old_init, new_init)
        changes.append("avatar")

    # 6. signup-capture.js, NewsArticle JSON-LD, RSS feed link
    if "signup-capture.js" not in text and "/assets/signup.js" in text:
        m = re.search(r'<script src="/assets/signup\.js\?v=7" defer>', text)
        if not m:
            raise RuntimeError(f"{path}: signup.js tag not found")
        text = text[: m.start()] + CAPTURE_SCRIPT + text[m.start():]
        changes.append("capture")

    new_text, n = re.subn(
        r'(<script type="application/ld\+json">\s*\{\s*"@context":\s*"https://schema\.org",\s*)"@type":\s*"Article"',
        r'\1"@type":"NewsArticle"',
        text,
    )
    if n:
        text = new_text
        changes.append("newsarticle")

    if 'application/rss+xml' not in text:
        text = text.replace("</head>", FEED_LINK + "</head>", 1)
        changes.append("feedlink")

    # 7. edition-shell.css and edition-shell.js
    css_m = re.search(r'<link rel="stylesheet" href="/assets/edition-shell\.css[^"]*">', text)
    if css_m:
        if css_m.group(0) != SHELL_CSS_TAG:
            text = text[: css_m.start()] + SHELL_CSS_TAG + text[css_m.end():]
            changes.append("shellcss")
    else:
        text = text.replace("</head>", SHELL_CSS_TAG + "</head>", 1)
        changes.append("shellcss")

    js_m = re.search(r'<script src="/assets/edition-shell\.js[^"]*" defer></script>', text)
    if js_m:
        if js_m.group(0) != SHELL_JS_TAG:
            text = text[: js_m.start()] + SHELL_JS_TAG + text[js_m.end():]
            changes.append("shelljs")
    else:
        bi = text.rfind("</body>")
        if bi < 0:
            raise RuntimeError(f"{path}: missing </body> tag")
        text = text[:bi] + SHELL_JS_TAG + text[bi:]
        changes.append("shelljs")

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
