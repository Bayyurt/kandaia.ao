#!/usr/bin/env python3
"""Run editorial, privacy, and preview/live QA checks on a built Kanda IA newsletter edition."""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import re
import socketserver
import threading
from pathlib import Path

REQUIRED_FILES = [
    "index.html",
    "en/index.html",
    "email.html",
    "whatsapp-pt.txt",
    "whatsapp-en.txt",
    "kanda-still.png",
]
BANNED_PHRASES = ["na prática", "em português claro", "ai x brief", "formsubmit"]
PRIVATE_STRINGS = ["bedri", "bayyurt", "bedrialexandre", "firstmate", "local file only"]
PROCESS_NOTES = ["status:", "story cap", "sourcing method", "verification disclaimer"]


def check_edition(edition_dir: Path, preview: bool) -> list[str]:
    errors: list[str] = []
    for rel in REQUIRED_FILES:
        if not (edition_dir / rel).is_file():
            errors.append(f"Missing required file: {rel}")
    if errors:
        return errors

    text_files = ["index.html", "en/index.html", "email.html", "whatsapp-pt.txt", "whatsapp-en.txt"]
    for rel in text_files:
        raw = (edition_dir / rel).read_text(encoding="utf-8")
        no_data = re.sub(r'data:[^"\')\s>]+', "", raw)
        if preview:
            no_data = no_data.replace("https://bayyurt.github.io/kanda-preview/", "https://PREVIEW_HOST/")
            no_data = no_data.replace("bayyurt.github.io/kanda-preview/", "PREVIEW_HOST/")
        low = no_data.lower()

        for phrase in BANNED_PHRASES:
            if phrase in low:
                errors.append(f"{rel}: banned phrase found: {phrase!r}")
        for priv in PRIVATE_STRINGS:
            if priv in low:
                errors.append(f"{rel}: private string found: {priv!r}")
        for note in PROCESS_NOTES:
            if note in low:
                errors.append(f"{rel}: internal process note found: {note!r}")

    email_html = (edition_dir / "email.html").read_text(encoding="utf-8").lower()
    if "<script" in email_html:
        errors.append("email.html: <script> tags are not allowed in email HTML")

    for page_rel in ("index.html", "en/index.html"):
        html_text = (edition_dir / page_rel).read_text(encoding="utf-8")
        has_noindex = 'name="robots" content="noindex"' in html_text
        has_signup = "/assets/signup.js" in html_text
        if preview:
            if not has_noindex:
                errors.append(f"{page_rel}: --preview requires <meta name=\"robots\" content=\"noindex\">")
            if has_signup:
                errors.append(f"{page_rel}: --preview must not load /assets/signup.js")
        else:
            if has_noindex:
                errors.append(f"{page_rel}: live edition must not contain noindex")
            if "/assets/signup.js?v=7" not in html_text:
                errors.append(f"{page_rel}: live edition must load /assets/signup.js?v=7")

        sources_m = re.search(r'<ol class="sources">(.*?)</ol>', html_text, re.S)
        if not sources_m:
            errors.append(f"{page_rel}: missing <ol class=\"sources\">")
        else:
            hrefs = re.findall(r'href="([^"]+)"', sources_m.group(1))
            if not hrefs:
                errors.append(f"{page_rel}: <ol class=\"sources\"> has no links")
            for href in hrefs:
                if not href.startswith("https://"):
                    errors.append(f"{page_rel}: source link must start with https:// ({href})")

    # seo checks: lead-story title, meta description and NewsArticle JSON-LD
    for page_rel in ("index.html", "en/index.html"):
        html_text = (edition_dir / page_rel).read_text(encoding="utf-8")
        head = html_text[: html_text.find("</head>")]
        title_m = re.search(r"<title>(.*?)</title>", head, re.S)
        if not title_m or not title_m.group(1).strip().endswith("· Kanda IA"):
            errors.append(f"{page_rel}: <title> must be the lead story, the date and Kanda IA")
        if not re.search(r'<meta name="description" content="[^"]+"', head):
            errors.append(f"{page_rel}: missing meta description")
        ld_m = re.search(r'<script type="application/ld\+json">(.*?)</script>', head, re.S)
        if not ld_m:
            errors.append(f"{page_rel}: missing Article JSON-LD")
        else:
            try:
                ld = json.loads(ld_m.group(1).replace("<\\/", "</"))
                if ld.get("@type") not in ("NewsArticle", "Article"):
                    errors.append(f"{page_rel}: JSON-LD @type must be NewsArticle")
            except json.JSONDecodeError as exc:
                errors.append(f"{page_rel}: invalid JSON-LD ({exc})")
        if 'rel="canonical"' not in head:
            errors.append(f"{page_rel}: missing canonical link")

    # inline signup block: every edition page needs a permanent form, not only the pop-up
    for page_rel in ("index.html", "en/index.html"):
        html_text = (edition_dir / page_rel).read_text(encoding="utf-8")
        if 'id="subscrever"' not in html_text or "data-kanda-inline-signup" not in html_text:
            errors.append(f"{page_rel}: missing inline signup block (#subscrever)")
        elif 'method="post"' not in html_text:
            errors.append(f"{page_rel}: signup form must use method=post")
        if not preview and "/assets/signup-capture.js" not in html_text:
            errors.append(f"{page_rel}: live edition must load /assets/signup-capture.js")

    # unified Riso shell: frontpage .riso-ambient + sticky 5-tab site header + edition-shell CSS/JS
    required_nav = [
        "https://kandaia.ao/aprender/",
        "https://kandaia.ao/experimentar/",
        "https://kandaia.ao/comunidade/",
        "https://kandaia.ao/newsletter/",
        "https://kandaia.ao/blog/",
    ]
    for page_rel in ("index.html", "en/index.html"):
        html_text = (edition_dir / page_rel).read_text(encoding="utf-8")
        if 'class="riso-ambient"' not in html_text:
            errors.append(f"{page_rel}: missing .riso-ambient background layer")
        if "kanda-site-top" not in html_text:
            errors.append(f"{page_rel}: missing unified header.top.kanda-site-top")
        for nav_url in required_nav:
            if f'href="{nav_url}"' not in html_text:
                errors.append(f"{page_rel}: missing top nav link {nav_url}")
        if preview:
            if 'id="kanda-edition-shell-css"' not in html_text:
                errors.append(f"{page_rel}: --preview must inline kanda-edition-shell-css")
            if 'id="kanda-edition-shell-js"' not in html_text:
                errors.append(f"{page_rel}: --preview must inline kanda-edition-shell-js")
        else:
            if "/assets/edition-shell.css?v=1" not in html_text:
                errors.append(f"{page_rel}: live edition must load /assets/edition-shell.css?v=1")
            if "/assets/edition-shell.js?v=1" not in html_text:
                errors.append(f"{page_rel}: live edition must load /assets/edition-shell.js?v=1")

    edition_json_path = edition_dir / "edition.json"
    if edition_json_path.is_file():
        raw_json = edition_json_path.read_text(encoding="utf-8")
        low_json = raw_json.lower()
        for phrase in BANNED_PHRASES:
            if phrase in low_json:
                errors.append(f"edition.json: banned phrase found: {phrase!r}")
        for priv in PRIVATE_STRINGS:
            if priv in low_json:
                errors.append(f"edition.json: private string found: {priv!r}")
        for note in PROCESS_NOTES:
            if note in low_json:
                errors.append(f"edition.json: internal process note found: {note!r}")
        try:
            payload = json.loads(raw_json)
        except json.JSONDecodeError as exc:
            errors.append(f"edition.json: invalid JSON ({exc})")
        else:
            if not isinstance(payload, dict):
                errors.append("edition.json: root must be a JSON object")
            else:
                for idx, story in enumerate(payload.get("stories") or [], 1):
                    snip_raw = story.get("snip_path")
                    if not snip_raw:
                        continue
                    snip_str = str(snip_raw)
                    snip_p = Path(snip_str)
                    num = story.get("num") or f"{idx:02d}"
                    if (
                        snip_p.is_absolute()
                        or re.match(r"^[A-Za-z]:[\\/]", snip_str)
                        or ".." in snip_p.parts
                    ):
                        errors.append(
                            f"edition.json: story {num} snip_path must be relative without '..' ({snip_str})"
                        )
                    elif not (edition_dir / snip_p).is_file():
                        errors.append(
                            f"edition.json: story {num} snip_path missing: {snip_str}"
                        )

    return errors


def capture_screenshots(edition_dir: Path, shots_dir: Path) -> None:
    from playwright.sync_api import sync_playwright

    shots_dir.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(edition_dir))

    class QuietServer(socketserver.TCPServer):
        allow_reuse_address = True

    with QuietServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        t = threading.Thread(target=httpd.serve_forever, daemon=True)
        t.start()
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch()
                for lang_slug, route in [("pt", "/"), ("en", "/en/")]:
                    for device, (w, h) in [("phone", (390, 844)), ("desktop", (1280, 800))]:
                        page = browser.new_page(viewport={"width": w, "height": h})
                        page.goto(f"http://127.0.0.1:{port}{route}", wait_until="domcontentloaded")
                        page.wait_for_timeout(1200)
                        page.screenshot(path=str(shots_dir / f"{lang_slug}-{device}.png"), full_page=True)
                        page.close()
                browser.close()
        finally:
            httpd.shutdown()


def main() -> int:
    parser = argparse.ArgumentParser(description="QA check a built Kanda IA newsletter edition.")
    parser.add_argument("edition_dir", type=Path, help="Built edition directory")
    parser.add_argument("--preview", action="store_true", help="Validate as noindex preview")
    parser.add_argument("--screenshots", type=Path, help="Optional directory to save phone/desktop screenshots")
    args = parser.parse_args()

    errors = check_edition(args.edition_dir, args.preview)
    if errors:
        for err in errors:
            print(f"ERROR: {err}")
        return 1

    if args.screenshots:
        capture_screenshots(args.edition_dir, args.screenshots)
        print(f"Screenshots saved to {args.screenshots}")

    print(f"QA PASSED: {args.edition_dir} (preview={args.preview})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
