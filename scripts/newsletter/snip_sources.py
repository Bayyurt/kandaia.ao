#!/usr/bin/env python3
"""Capture 600x360 JPEG source snips from original article URLs using Playwright."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Capture headline/lede snips for newsletter stories.")
    parser.add_argument("edition_json", type=Path, help="Path to edition JSON file")
    parser.add_argument("--out", type=Path, required=True, help="Directory to save <num>.jpg snips")
    parser.add_argument("--width", type=int, default=1200, help="Viewport width (default: 1200)")
    parser.add_argument("--height", type=int, default=800, help="Viewport height (default: 800)")
    args = parser.parse_args()

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed. Install with: pip install -r requirements-dev.txt")
        return 1

    data = json.loads(args.edition_json.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    ok_count, fail_list = 0, []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(viewport={"width": args.width, "height": args.height})
        for idx, story in enumerate(data.get("stories", []), 1):
            num = story.get("num") or f"{idx:02d}"
            url = story["url"]
            dest = args.out / f"{num}.jpg"
            page = context.new_page()
            try:
                resp = page.goto(url, wait_until="domcontentloaded", timeout=20000)
                status = resp.status if resp else 0
                if status >= 400:
                    fail_list.append((num, url, f"HTTP {status}"))
                    continue
                page.wait_for_timeout(1200)
                page.screenshot(
                    path=str(dest),
                    type="jpeg",
                    quality=82,
                    clip={"x": 0, "y": 0, "width": min(600, args.width), "height": min(360, args.height)},
                )
                ok_count += 1
                print(f"[OK] {num} -> {dest.name} ({url})")
            except Exception as exc:
                fail_list.append((num, url, str(exc)))
                print(f"[FAIL] {num} ({url}): {exc}")
            finally:
                page.close()
        browser.close()

    print(f"Summary: {ok_count} captured, {len(fail_list)} failed")
    return 0 if not fail_list else 1


if __name__ == "__main__":
    raise SystemExit(main())
