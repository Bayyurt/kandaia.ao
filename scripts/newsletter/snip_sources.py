#!/usr/bin/env python3
"""Fetch uncropped editorial images for newsletter stories (HTTP + Playwright fallback)."""

from __future__ import annotations

import argparse
import io
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_ig_pack import _fetch_via_http, _fetch_via_playwright


def normalize_to_jpeg(raw: bytes, dest: Path, max_width: int = 720) -> tuple[int, int]:
    """Convert image bytes to RGB JPEG, scaling proportionally only if wider than max_width."""
    from PIL import Image

    with Image.open(io.BytesIO(raw)) as im:
        if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (244, 238, 223, 255))
            rgb = Image.alpha_composite(bg, rgba).convert("RGB")
        else:
            rgb = im.convert("RGB")
        w, h = rgb.size
        if w > max_width:
            nh = round(h * (max_width / w))
            rgb = rgb.resize((max_width, nh), Image.Resampling.LANCZOS)
            w, h = rgb.size
        rgb.save(dest, format="JPEG", quality=84, optimize=True)
        return w, h


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch uncropped editorial images for newsletter stories.")
    parser.add_argument("edition_json", type=Path, help="Path to edition JSON file")
    parser.add_argument("--out", type=Path, required=True, help="Directory to save <num>.jpg images")
    parser.add_argument("--max-width", type=int, default=720, help="Max JPEG width in pixels (default: 720)")
    args = parser.parse_args()

    data = json.loads(args.edition_json.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)

    stories = []
    for idx, story in enumerate(data.get("stories", []), 1):
        num = story.get("num") or f"{idx:02d}"
        stories.append({"num": num, "url": story["url"]})

    needed_pw: list[dict] = []
    ok_count = 0
    for st in stories:
        num = st["num"]
        dest = args.out / f"{num}.jpg"
        dl = _fetch_via_http(st["url"])
        if dl:
            raw, _, _ = dl
            try:
                w, h = normalize_to_jpeg(raw, dest, args.max_width)
                ok_count += 1
                print(f"[HTTP] {num} -> {dest.name} ({w}x{h})")
                continue
            except Exception:
                pass
        needed_pw.append(st)

    if needed_pw:
        _fetch_via_playwright(needed_pw, args.out)
        for st in needed_pw:
            num = st["num"]
            matches = sorted(args.out.glob(f"{num}.*"))
            if not matches:
                print(f"[FAIL] {num} ({st['url']})")
                continue
            src = matches[0]
            dest = args.out / f"{num}.jpg"
            w, h = normalize_to_jpeg(src.read_bytes(), dest, args.max_width)
            if src != dest:
                src.unlink(missing_ok=True)
            ok_count += 1
            print(f"[PW]   {num} -> {dest.name} ({w}x{h})")

    total = len(stories)
    print(f"Summary: {ok_count}/{total} editorial images saved to {args.out}")
    return 0 if ok_count == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
