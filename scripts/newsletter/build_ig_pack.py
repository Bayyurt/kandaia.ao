#!/usr/bin/env python3
"""Generate a Riso Mainframe Instagram pack (10 Stories + 12-slide Carousel + caption) from an edition JSON or HTML."""

from __future__ import annotations

import argparse
import base64
import html
import io
import json
import re
import urllib.parse
import urllib.request
from datetime import date as dt_date
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SITE_CSS = REPO_ROOT / "assets" / "site.css"

DESKTOP_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)
BAD_IMAGE_RE = re.compile(
    r"(logo|icon|avatar|favicon|sprite|pixel|spacer|placeholder|blank|1x1)",
    re.I,
)

KANDA_PATH = (
    "M50.00 12.37C48.95 12.37 47.86 12.46 46.86 12.64C45.87 12.81 44.87 13.08 44.03 13.44"
    "C43.19 13.79 42.40 14.24 41.80 14.77C41.19 15.30 40.70 15.93 40.40 16.63"
    "C40.10 17.34 39.96 18.14 40.01 19.01C40.06 19.89 40.30 20.85 40.73 21.88"
    "C41.15 22.90 41.77 24.01 42.56 25.17C43.34 26.32 44.33 27.55 45.44 28.80"
    "C46.55 30.04 47.85 31.35 49.23 32.65C50.61 33.94 52.15 35.28 53.73 36.57"
    "C55.31 37.87 57.01 39.17 58.70 40.40C60.39 41.63 62.15 42.84 63.87 43.94"
    "C65.59 45.04 67.34 46.09 69.00 47.01C70.66 47.92 72.30 48.75 73.83 49.42"
    "C75.36 50.09 76.83 50.65 78.17 51.04C79.51 51.43 80.76 51.68 81.87 51.77"
    "C82.97 51.85 83.96 51.78 84.81 51.56C85.66 51.34 86.37 50.96 86.95 50.46"
    "C87.53 49.96 87.97 49.29 88.29 48.55C88.61 47.81 88.80 46.93 88.87 46.02"
    "C88.95 45.10 88.90 44.08 88.76 43.08C88.62 42.08 88.37 41.00 88.04 40.01"
    "C87.72 39.01 87.30 38.00 86.82 37.11C86.34 36.21 85.78 35.35 85.18 34.66"
    "C84.58 33.97 83.92 33.36 83.22 32.95C82.53 32.54 81.78 32.26 81.02 32.20"
    "C80.26 32.13 79.45 32.24 78.64 32.56C77.82 32.88 76.98 33.41 76.14 34.13"
    "C75.29 34.85 74.43 35.78 73.57 36.89C72.72 37.99 71.85 39.31 71.01 40.75"
    "C70.17 42.19 69.33 43.83 68.52 45.54C67.71 47.26 66.92 49.14 66.18 51.04"
    "C65.43 52.93 64.72 54.95 64.07 56.94C63.42 58.93 62.82 60.98 62.30 62.96"
    "C61.79 64.93 61.33 66.92 60.97 68.78C60.61 70.64 60.33 72.46 60.17 74.12"
    "C60.00 75.79 59.93 77.36 59.97 78.75C60.01 80.15 60.16 81.41 60.42 82.49"
    "C60.68 83.57 61.05 84.49 61.52 85.23C61.99 85.97 62.58 86.53 63.24 86.92"
    "C63.89 87.32 64.66 87.53 65.46 87.61C66.27 87.69 67.16 87.58 68.06 87.38"
    "C68.95 87.17 69.91 86.80 70.81 86.36C71.72 85.92 72.66 85.35 73.51 84.73"
    "C74.36 84.12 75.19 83.40 75.90 82.67C76.60 81.94 77.24 81.14 77.71 80.36"
    "C78.19 79.58 78.56 78.75 78.74 77.97C78.91 77.18 78.95 76.39 78.77 75.64"
    "C78.60 74.89 78.25 74.16 77.69 73.48C77.13 72.81 76.37 72.17 75.43 71.59"
    "C74.48 71.01 73.32 70.48 72.01 70.00C70.70 69.53 69.18 69.12 67.55 68.76"
    "C65.91 68.41 64.10 68.11 62.22 67.87C60.34 67.64 58.30 67.46 56.27 67.34"
    "C54.23 67.22 52.09 67.16 50.00 67.16C47.91 67.16 45.77 67.22 43.73 67.34"
    "C41.70 67.46 39.66 67.64 37.78 67.87C35.90 68.11 34.09 68.41 32.45 68.76"
    "C30.82 69.12 29.30 69.53 27.99 70.00C26.68 70.48 25.52 71.01 24.57 71.59"
    "C23.63 72.17 22.87 72.81 22.31 73.48C21.75 74.16 21.40 74.89 21.23 75.64"
    "C21.05 76.39 21.09 77.18 21.26 77.97C21.44 78.75 21.81 79.58 22.29 80.36"
    "C22.76 81.14 23.40 81.94 24.10 82.67C24.81 83.40 25.64 84.12 26.49 84.73"
    "C27.34 85.35 28.28 85.92 29.19 86.36C30.09 86.80 31.05 87.17 31.94 87.38"
    "C32.84 87.58 33.73 87.69 34.54 87.61C35.34 87.53 36.11 87.32 36.76 86.92"
    "C37.42 86.53 38.01 85.97 38.48 85.23C38.95 84.49 39.32 83.57 39.58 82.49"
    "C39.84 81.41 39.99 80.15 40.03 78.75C40.07 77.36 40.00 75.79 39.83 74.12"
    "C39.67 72.46 39.39 70.64 39.03 68.78C38.67 66.92 38.21 64.93 37.70 62.96"
    "C37.18 60.98 36.58 58.93 35.93 56.94C35.28 54.95 34.57 52.93 33.82 51.04"
    "C33.08 49.14 32.29 47.26 31.48 45.54C30.67 43.83 29.83 42.19 28.99 40.75"
    "C28.15 39.31 27.28 37.99 26.43 36.89C25.57 35.78 24.71 34.85 23.86 34.13"
    "C23.02 33.41 22.18 32.88 21.36 32.56C20.55 32.24 19.74 32.13 18.98 32.20"
    "C18.22 32.26 17.47 32.54 16.78 32.95C16.08 33.36 15.42 33.97 14.82 34.66"
    "C14.22 35.35 13.66 36.21 13.18 37.11C12.70 38.00 12.28 39.01 11.96 40.01"
    "C11.63 41.00 11.38 42.08 11.24 43.08C11.10 44.08 11.05 45.10 11.13 46.02"
    "C11.20 46.93 11.39 47.81 11.71 48.55C12.03 49.29 12.47 49.96 13.05 50.46"
    "C13.63 50.96 14.34 51.34 15.19 51.56C16.04 51.78 17.03 51.85 18.13 51.77"
    "C19.24 51.68 20.49 51.43 21.83 51.04C23.17 50.65 24.64 50.09 26.17 49.42"
    "C27.70 48.75 29.34 47.92 31.00 47.01C32.66 46.09 34.41 45.04 36.13 43.94"
    "C37.85 42.84 39.61 41.63 41.30 40.40C42.99 39.17 44.69 37.87 46.27 36.57"
    "C47.85 35.28 49.39 33.94 50.77 32.65C52.15 31.35 53.45 30.04 54.56 28.80"
    "C55.67 27.55 56.66 26.32 57.44 25.17C58.23 24.01 58.85 22.90 59.27 21.88"
    "C59.70 20.85 59.94 19.89 59.99 19.01C60.04 18.14 59.90 17.34 59.60 16.63"
    "C59.30 15.93 58.81 15.30 58.20 14.77C57.60 14.24 56.81 13.79 55.97 13.44"
    "C55.13 13.08 54.13 12.81 53.14 12.64C52.14 12.46 51.05 12.37 50.00 12.37Z"
)

STATIC_LOGO_SVG = (
    '<svg viewBox="-14 -8 128 128" width="{size}" height="{size}" aria-hidden="true">'
    '<defs><path id="km" d="' + KANDA_PATH + '"/></defs>'
    '<g transform="translate(3,2.5)"><use href="#km" fill="none" stroke="#ffe800" stroke-width="15" stroke-linejoin="round"/></g>'
    '<g transform="translate(-2.5,-2)"><use href="#km" fill="none" stroke="#ff48b0" stroke-width="10" stroke-linejoin="round"/><circle cx="50" cy="52.37" r="8" fill="#ff48b0"/></g>'
    '<g><use href="#km" fill="none" stroke="#0078bf" stroke-width="5.5" stroke-linejoin="round"/><circle cx="50" cy="52.37" r="6.6" fill="#0078bf"/></g>'
    "</svg>"
)

GRAIN_BG = (
    'url("data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' width=\'160\' height=\'160\'%3E'
    '%3Cfilter id=\'n\'%3E%3CfeTurbulence type=\'fractalNoise\' baseFrequency=\'.9\' numOctaves=\'3\' '
    'stitchTiles=\'stitch\'/%3E%3CfeColorMatrix values=\'0 0 0 0 .2 0 0 0 0 .2 0 0 0 0 .3 0 0 0 .06 0\'/%3E'
    '%3C/filter%3E%3Crect width=\'100%25\' height=\'100%25\' filter=\'url(%23n)\'/%3E%3C/svg%3E")'
)


def extract_font_faces() -> str:
    """Extract embedded @font-face declarations from assets/site.css."""
    if not SITE_CSS.is_file():
        return ""
    css = SITE_CSS.read_text(encoding="utf-8")
    faces = re.findall(r"@font-face\{[^}]+\}", css)
    return "\n".join(faces)


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def strip_tags(raw: str) -> str:
    text = re.sub(r"<br\s*/?>", "\n", raw, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).strip()


def infer_image_mime_and_ext(raw: bytes, content_type: str = "", url: str = "") -> tuple[str, str] | None:
    """Infer (mime, ext) from magic bytes, Content-Type header, or URL suffix."""
    ct = content_type.split(";")[0].strip().lower()
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg", "jpg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png", "png"
    if raw.startswith(b"RIFF") and raw[8:12] == b"WEBP":
        return "image/webp", "webp"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "image/gif", "gif"
    if len(raw) >= 12 and raw[4:8] == b"ftyp" and raw[8:12] in (b"avif", b"avis", b"mif1"):
        return "image/avif", "avif"
    if ct.startswith("image/") and "svg" not in ct:
        ext_map = {"image/jpeg": "jpg", "image/jpg": "jpg", "image/png": "png", "image/webp": "webp", "image/avif": "avif", "image/gif": "gif"}
        ext = ext_map.get(ct, ct.split("/", 1)[1])
        return ct, ext
    path_ext = Path(urllib.parse.urlparse(url).path).suffix.lower().lstrip(".")
    if path_ext in ("jpg", "jpeg", "png", "webp", "avif", "gif"):
        mime = "image/jpeg" if path_ext in ("jpg", "jpeg") else f"image/{path_ext}"
        return mime, ("jpg" if path_ext == "jpeg" else path_ext)
    return None


def measure_image_aspect(raw: bytes) -> float | None:
    """Return width/height aspect ratio via Pillow when decodable, else None."""
    try:
        from PIL import Image

        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
            if w > 0 and h > 0:
                return w / h
    except Exception:
        return None
    return None


def bytes_to_data_uri(raw: bytes, mime: str) -> str:
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def encode_image_file(path: Path) -> tuple[str, float | None]:
    raw = path.read_bytes()
    info = infer_image_mime_and_ext(raw, url=path.name)
    mime = info[0] if info else "image/png"
    return bytes_to_data_uri(raw, mime), measure_image_aspect(raw)


def resolve_local_image(rel_or_abs: str | None, base_dir: Path) -> tuple[str | None, float | None]:
    if not rel_or_abs:
        return None, None
    candidate = Path(rel_or_abs)
    if not candidate.is_absolute():
        if (base_dir / candidate).is_file():
            candidate = base_dir / candidate
        elif (REPO_ROOT / candidate).is_file():
            candidate = REPO_ROOT / candidate
    if not candidate.is_file():
        return None, None
    return encode_image_file(candidate)


def _is_candidate_usable(url: str) -> bool:
    if not url or url.startswith("data:"):
        return False
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return False
    if parsed.path.lower().endswith(".svg"):
        return False
    if BAD_IMAGE_RE.search(parsed.path):
        return False
    return True


def _extract_jsonld_images(obj: object, out: list[str]) -> None:
    if isinstance(obj, dict):
        img = obj.get("image")
        if isinstance(img, str):
            out.append(img)
        elif isinstance(img, list):
            for item in img:
                _extract_jsonld_images({"image": item}, out)
        elif isinstance(img, dict):
            if isinstance(img.get("url"), str):
                out.append(img["url"])
        for v in obj.values():
            if isinstance(v, (dict, list)):
                _extract_jsonld_images(v, out)
    elif isinstance(obj, list):
        for item in obj:
            _extract_jsonld_images(item, out)


def extract_candidate_image_urls(page_html: str, base_url: str) -> list[str]:
    """Extract ordered candidate editorial image URLs from HTML."""
    candidates: list[str] = []

    def add(raw_url: str | None) -> None:
        if not raw_url:
            return
        cleaned = html.unescape(raw_url).strip()
        if not cleaned or cleaned.startswith("data:"):
            return
        joined = urllib.parse.urljoin(base_url, cleaned)
        if _is_candidate_usable(joined) and joined not in candidates:
            candidates.append(joined)

    # 1. OpenGraph & Twitter meta tags
    meta_keys = ("og:image:secure_url", "og:image", "twitter:image", "twitter:image:src")
    for key in meta_keys:
        for pat in (
            rf'<meta[^>]+(?:property|name)=["\']{re.escape(key)}["\'][^>]+content=["\']([^"\']+)["\']',
            rf'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']{re.escape(key)}["\']',
        ):
            for m in re.finditer(pat, page_html, re.I):
                add(m.group(1))

    # 2. JSON-LD image fields
    for m in re.finditer(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', page_html, re.I | re.S):
        try:
            payload = json.loads(html.unescape(m.group(1)))
            found: list[str] = []
            _extract_jsonld_images(payload, found)
            for u in found:
                add(u)
        except Exception:
            continue

    # 3. First non-icon <img> inside <article> or <main>
    for container_pat in (r"<article\b[^>]*>(.*?)</article>", r"<main\b[^>]*>(.*?)</main>"):
        cm = re.search(container_pat, page_html, re.I | re.S)
        if cm:
            for im in re.finditer(r'<img\b[^>]+src=["\']([^"\']+)["\']', cm.group(1), re.I):
                add(im.group(1))

    return candidates


def _download_image_http(img_url: str, referer: str) -> tuple[bytes, str, str] | None:
    req = urllib.request.Request(
        img_url,
        headers={
            "User-Agent": DESKTOP_UA,
            "Accept": "image/avif,image/webp,image/png,image/jpeg,image/*;q=0.8,*/*;q=0.5",
            "Referer": referer,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status >= 400:
                return None
            raw = resp.read(8 * 1024 * 1024)
            if len(raw) < 4096:
                return None
            ct = resp.headers.get("Content-Type", "")
            inferred = infer_image_mime_and_ext(raw, ct, img_url)
            if not inferred:
                return None
            mime, ext = inferred
            return raw, mime, ext
    except Exception:
        return None


def _fetch_via_http(story_url: str) -> tuple[bytes, str, str] | None:
    req = urllib.request.Request(
        story_url,
        headers={
            "User-Agent": DESKTOP_UA,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,pt;q=0.8",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status >= 400:
                return None
            final_url = resp.geturl() or story_url
            page_html = resp.read(450_000).decode("utf-8", "ignore")
    except Exception:
        return None

    for candidate in extract_candidate_image_urls(page_html, final_url):
        dl = _download_image_http(candidate, final_url)
        if dl:
            return dl
    return None


def _fetch_via_playwright(stories_needed: list[dict], media_dir: Path) -> None:
    """Use headless Chromium to extract editorial images for stories blocked by HTTP."""
    if not stories_needed:
        return
    from playwright.sync_api import sync_playwright

    js_extract = """() => {
      const out = [];
      const add = (u) => { if (u && !u.startsWith('data:')) out.push(u); };
      for (const sel of [
        'meta[property="og:image:secure_url"]',
        'meta[property="og:image"]',
        'meta[name="twitter:image"]',
        'meta[name="twitter:image:src"]'
      ]) {
        const el = document.querySelector(sel);
        if (el && el.content) add(el.content);
      }
      for (const sc of document.querySelectorAll('script[type="application/ld+json"]')) {
        try {
          const walk = (o) => {
            if (!o || typeof o !== 'object') return;
            if (typeof o.image === 'string') add(o.image);
            else if (Array.isArray(o.image)) o.image.forEach(x => typeof x === 'string' ? add(x) : (x && x.url && add(x.url)));
            else if (o.image && typeof o.image === 'object' && o.image.url) add(o.image.url);
            Object.values(o).forEach(v => typeof v === 'object' && walk(v));
          };
          walk(JSON.parse(sc.textContent || '{}'));
        } catch {}
      }
      const imgs = Array.from(document.querySelectorAll('article img, main img, img'))
        .map(img => ({
          src: img.currentSrc || img.src || '',
          w: img.naturalWidth || 0,
          h: img.naturalHeight || 0
        }))
        .filter(i => i.src && i.w >= 320 && i.h >= 180)
        .filter(i => {
          const ar = i.w / i.h;
          return ar >= 0.5 && ar <= 3.0 && !/(logo|icon|avatar|favicon|sprite|pixel|spacer|placeholder|blank|1x1)/i.test(i.src);
        })
        .sort((a, b) => (b.w * b.h) - (a.w * a.h));
      for (const i of imgs) add(i.src);
      return out;
    }"""

    with sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(
            viewport={"width": 1280, "height": 800},
            user_agent=DESKTOP_UA,
        )
        for story in stories_needed:
            num = story["num"]
            url = story["url"]
            page = context.new_page()
            saved = False
            try:
                page.goto(url, wait_until="domcontentloaded", timeout=20000)
                page.wait_for_timeout(1500)
                candidates = page.evaluate(js_extract) or []
                for cand in candidates:
                    joined = urllib.parse.urljoin(page.url or url, cand)
                    if not _is_candidate_usable(joined):
                        continue
                    try:
                        resp = page.request.get(joined, timeout=12000)
                        if not resp.ok:
                            continue
                        raw = resp.body()
                        if len(raw) < 4096:
                            continue
                        inferred = infer_image_mime_and_ext(raw, resp.headers.get("content-type", ""), joined)
                        if not inferred:
                            continue
                        mime, ext = inferred
                        dest = media_dir / f"{num}.{ext}"
                        dest.write_bytes(raw)
                        story["photo_uri"] = bytes_to_data_uri(raw, mime)
                        story["photo_aspect"] = measure_image_aspect(raw)
                        print(f"[MEDIA PW] {num} -> {dest.name} ({joined[:80]})")
                        saved = True
                        break
                    except Exception:
                        continue

                if not saved:
                    # Last resort: clean <article> or <main> region capture with chrome hidden
                    page.add_style_tag(
                        content="header, nav, aside, footer, [class*='cookie'], [class*='banner'] { display: none !important; }"
                    )
                    target = page.locator("article, main").first
                    dest = media_dir / f"{num}.jpg"
                    if target.count() > 0:
                        box = target.bounding_box()
                        if box and box["width"] >= 300 and box["height"] >= 200:
                            clip_w = min(box["width"], 1100)
                            clip_h = min(box["height"], 620)
                            raw = page.screenshot(
                                type="jpeg",
                                quality=86,
                                clip={"x": box["x"], "y": box["y"], "width": clip_w, "height": clip_h},
                            )
                            dest.write_bytes(raw)
                            story["photo_uri"] = bytes_to_data_uri(raw, "image/jpeg")
                            story["photo_aspect"] = measure_image_aspect(raw)
                            print(f"[MEDIA PW-REGION] {num} -> {dest.name}")
                            saved = True
            except Exception as exc:
                print(f"[MEDIA FAIL] {num} ({url}): {exc}")
            finally:
                page.close()
        browser.close()


def _decode_data_uri(uri: str) -> tuple[bytes | None, float | None]:
    """Decode a base64 image data URI and measure its aspect ratio."""
    m = re.match(r"^data:image/[^;]+;base64,(.+)$", uri.strip(), re.I | re.S)
    if not m:
        return None, None
    try:
        raw = base64.b64decode(m.group(1))
        return raw, measure_image_aspect(raw)
    except Exception:
        return None, None


def fetch_story_images(edition: dict, media_dir: Path, refresh: bool = False, no_fetch: bool = False) -> None:
    """Populate story['photo_uri'] and story['photo_aspect'] using cache, HTTP, Playwright, and embedded fallback."""
    media_dir.mkdir(parents=True, exist_ok=True)
    need_pw: list[dict] = []

    for story in edition["stories"]:
        if story.get("photo_uri"):
            continue
        num = story["num"]
        cached = sorted(media_dir.glob(f"{num}.*"))
        if cached and not refresh:
            uri, aspect = encode_image_file(cached[0])
            story["photo_uri"] = uri
            story["photo_aspect"] = aspect
            print(f"[MEDIA CACHE] {num} -> {cached[0].name}")
            continue
        if no_fetch or not story.get("url"):
            continue

        dl = _fetch_via_http(story["url"])
        if dl:
            raw, mime, ext = dl
            dest = media_dir / f"{num}.{ext}"
            for old in cached:
                old.unlink(missing_ok=True)
            dest.write_bytes(raw)
            story["photo_uri"] = bytes_to_data_uri(raw, mime)
            story["photo_aspect"] = measure_image_aspect(raw)
            print(f"[MEDIA HTTP] {num} -> {dest.name}")
        else:
            need_pw.append(story)

    if need_pw and not no_fetch:
        _fetch_via_playwright(need_pw, media_dir)

    for story in edition["stories"]:
        if not story.get("photo_uri") and story.get("embedded_photo_uri"):
            story["photo_uri"] = story["embedded_photo_uri"]
            story["photo_aspect"] = story.get("embedded_photo_aspect")
            print(f"[MEDIA EMBED] {story['num']} -> embedded HTML image")


def load_from_json(path: Path) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    json_dir = path.parent
    stories = []
    for idx, s in enumerate(data.get("stories", []), 1):
        why_raw = s.get("why_pt", "")
        if isinstance(why_raw, list):
            why_lines = [str(x).strip() for x in why_raw if str(x).strip()]
        else:
            why_lines = [x.strip() for x in str(why_raw).splitlines() if x.strip()]
        photo_uri, photo_aspect = resolve_local_image(s.get("photo_path"), json_dir)
        embedded_uri, embedded_aspect = resolve_local_image(s.get("snip_path"), json_dir)
        stories.append(
            {
                "num": str(s.get("num") or f"{idx:02d}"),
                "tape": s.get("tape") or ("b", "y", "p")[(idx - 1) % 3],
                "region_pt": s.get("region_pt", "Mundo"),
                "title_pt": s["title_pt"],
                "source_cap_pt": f"{s['source_name']} · {s.get('source_date_pt', '')}".strip(" ·"),
                "source_name": s["source_name"],
                "url": s.get("url", ""),
                "photo_uri": photo_uri,
                "photo_aspect": photo_aspect,
                "embedded_photo_uri": embedded_uri,
                "embedded_photo_aspect": embedded_aspect,
                "brief_pt": s["brief_pt"],
                "why_lines": why_lines,
                "ig_summary_pt": s.get("ig_summary_pt", ""),
                "ig_why_pt": s.get("ig_why_pt", ""),
                "ig_stat_pt": s.get("ig_stat_pt", ""),
                "ig_layout": str(s.get("ig_layout", "") or "").strip().lower(),
            }
        )
    return {
        "edition": str(data["edition"]),
        "date": data["date"],
        "date_pt": data["date_pt"],
        "window_pt": data.get("window_pt", data["date_pt"]),
        "tldr_pt": data.get("tldr_pt", ""),
        "ig_caption_pt": str(data.get("ig_caption_pt", "") or ""),
        "ig_hook_pt": str(data.get("ig_hook_pt", "") or ""),
        "ig_also_pt": str(data.get("ig_also_pt", "") or ""),
        "li_caption_pt": str(data.get("li_caption_pt", "") or ""),
        "li_hook_pt": str(data.get("li_hook_pt", "") or ""),
        "li_also_pt": str(data.get("li_also_pt", "") or ""),
        "li_doc_title_pt": str(data.get("li_doc_title_pt", "") or ""),
        "li_first_comment_pt": str(data.get("li_first_comment_pt", "") or ""),
        "stories": stories,
    }


def load_from_html(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")

    ed_m = re.search(r'<p class="issue"><span lang="pt">Edição\s+(\d+)\s*·\s*período\s+([^<]+)</span>', raw)
    edition = ed_m.group(1) if ed_m else "00"
    window_pt = html.unescape(ed_m.group(2)).strip() if ed_m else ""

    bd_m = re.search(r'<span class="bd"><span lang="pt">([^<]+)</span>', raw)
    date_pt = html.unescape(bd_m.group(1)).strip() if bd_m else window_pt

    canon_m = re.search(r'<link rel="canonical" href="[^"]*/(\d{4}-\d{2}-\d{2})/', raw)
    date = canon_m.group(1) if canon_m else path.parent.name

    top10_m = re.search(r'<section id="top10".*?</section>', raw, re.S)
    if not top10_m:
        raise RuntimeError(f'Could not find <section id="top10"> in {path}')
    cards = re.findall(r'<article\b[^>]*class="card"[^>]*>.*?</article>', top10_m.group(0), re.S)
    if not cards:
        raise RuntimeError(f'No <article class="card"> found inside #top10 in {path}')

    stories = []
    for idx, card in enumerate(cards, 1):
        tape_m = re.search(r'<span class="tape ([byp])"', card)
        tape = tape_m.group(1) if tape_m else ("b", "y", "p")[(idx - 1) % 3]

        reg_m = re.search(r'<div class="strip"><span><span lang="pt">([^<]+)</span>', card)
        region_pt = html.unescape(reg_m.group(1)).strip() if reg_m else "Mundo"

        num_m = re.search(r'<h3><span class="num">([^<]+)</span><span lang="pt">(.*?)</span>', card, re.S)
        num = html.unescape(num_m.group(1)).strip() if num_m else f"{idx:02d}"
        title_pt = strip_tags(num_m.group(2)) if num_m else ""

        cap_m = re.search(r'<a class="cap" href="([^"]+)"[^>]*><span lang="pt">(.*?)</span>', card, re.S)
        url = html.unescape(cap_m.group(1)) if cap_m else ""
        source_cap_pt = strip_tags(cap_m.group(2)) if cap_m else ""
        source_name = source_cap_pt.split(" · ")[0].strip() if source_cap_pt else ""

        embedded_uri = None
        embedded_aspect = None
        shot_m = re.search(r'<figure class="shot">.*?<img\b([^>]+)>', card, re.S | re.I)
        if shot_m:
            attrs = shot_m.group(1)
            src_m = re.search(r'src=["\'](data:image/[^"\']+)["\']', attrs, re.I)
            if src_m:
                embedded_uri = html.unescape(src_m.group(1))
                _, embedded_aspect = _decode_data_uri(embedded_uri)
                if embedded_aspect is None:
                    wm = re.search(r'\bwidth=["\'](\d+)["\']', attrs, re.I)
                    hm = re.search(r'\bheight=["\'](\d+)["\']', attrs, re.I)
                    if wm and hm and int(hm.group(1)) > 0:
                        embedded_aspect = int(wm.group(1)) / int(hm.group(1))

        brief_m = re.search(r'<p class="brief"><span lang="pt">(.*?)</span><span lang="en">', card, re.S)
        brief_pt = strip_tags(brief_m.group(1)) if brief_m else ""

        why_all = re.findall(r'<p class="why">.*?</b>\s*<span lang="pt">(.*?)</span><span lang="en">', card, re.S)
        why_raw = why_all[0] if why_all else ""
        why_lines = [line.strip() for line in strip_tags(why_raw).splitlines() if line.strip()]

        stories.append(
            {
                "num": num,
                "tape": tape,
                "region_pt": region_pt,
                "title_pt": title_pt,
                "source_cap_pt": source_cap_pt,
                "source_name": source_name,
                "url": url,
                "photo_uri": None,
                "photo_aspect": None,
                "embedded_photo_uri": embedded_uri,
                "embedded_photo_aspect": embedded_aspect,
                "brief_pt": brief_pt,
                "why_lines": why_lines,
                "ig_summary_pt": "",
                "ig_why_pt": "",
                "ig_stat_pt": "",
                "ig_layout": "",
            }
        )

    return {
        "edition": edition,
        "date": date,
        "date_pt": date_pt,
        "window_pt": window_pt,
        "ig_caption_pt": "",
        "ig_hook_pt": "",
        "ig_also_pt": "",
        "li_caption_pt": "",
        "li_hook_pt": "",
        "li_also_pt": "",
        "li_doc_title_pt": "",
        "li_first_comment_pt": "",
        "stories": stories,
    }


def compact_summary(story: dict, max_chars: int = 235) -> str:
    """Return a punchy 2-3 sentence PT-AO summary sized for IG readability."""
    custom = story.get("ig_summary_pt", "").strip()
    if custom:
        return custom
    text = re.sub(r"\s+", " ", story["brief_pt"]).strip()
    if len(text) <= max_chars:
        return text
    sentences = re.split(r"(?<=[.!?])\s+", text)
    picked: list[str] = []
    for sent in sentences:
        candidate = " ".join(picked + [sent]).strip()
        if len(candidate) <= max_chars or not picked:
            picked.append(sent)
            if len(picked) == 3:
                break
        else:
            break
    out = " ".join(picked).strip()
    if len(out) > max_chars + 35:
        out = out[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return out


def compact_why(story: dict, max_chars: int = 155) -> str:
    """Return a single crisp 'Nota Kanda' takeaway line."""
    custom = story.get("ig_why_pt", "").strip()
    if custom:
        return custom
    lines = story.get("why_lines") or []
    if not lines:
        return ""
    for line in lines:
        if "angola" in line.lower() and len(line) <= max_chars:
            return line
    for line in lines:
        if len(line) <= max_chars:
            return line
    first = lines[0]
    if len(first) <= max_chars + 25:
        return first
    return first[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def story_accent(story: dict) -> str:
    reg = story["region_pt"].lower()
    if "angola" in reg:
        return "#0078bf"
    if "áfrica" in reg or "africa" in reg:
        return "#ff48b0"
    if story.get("tape") == "p":
        return "#ff48b0"
    return "#0078bf"


def compute_photo_height(aspect: float | None, width: int, min_h: int, max_h: int, default_h: int) -> int:
    """Return a clamped aspect-aware pixel height for a given image width."""
    if aspect is None or aspect <= 0:
        return default_h
    return max(min_h, min(max_h, round(width / aspect)))


def render_framed_img(story: dict) -> str:
    """Return smart-framed HTML for a story's real news image."""
    uri = story.get("photo_uri")
    if not uri:
        return ""
    aspect = story.get("photo_aspect")
    if aspect is not None and (aspect < 1.15 or aspect > 2.35):
        return (
            f'<img class="img-blur" src="{uri}" alt="">'
            f'<img class="img-contain" src="{uri}" alt="">'
        )
    return f'<img class="img-cover" src="{uri}" alt="">'


LAYOUT_ORDER = ("gazeta", "cartaz", "blueprint", "frontpage")


def _clean_stat_value(raw_num: str) -> str:
    return raw_num.strip().rstrip(".,;:")


def _format_scale_word(word: str) -> str:
    low = word.lower()
    if low.startswith("bili") or low.startswith("bilh"):
        return "B"
    if low.startswith("milh"):
        return "M"
    return ""


def _short_label(raw: str, max_len: int = 24) -> str:
    cleaned = re.sub(r"\s+", " ", raw).strip(" .,:;-–—").upper()
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[:max_len].rsplit(" ", 1)[0].strip(" .,:;-–—")


def _parse_explicit_stats(raw: object) -> list[tuple[str, str]]:
    items: list[tuple[str, str]] = []
    if not raw:
        return items
    entries = raw if isinstance(raw, list) else [raw]
    for entry in entries:
        if isinstance(entry, dict):
            val = str(entry.get("value") or entry.get("num") or "").strip()
            lbl = str(entry.get("label") or entry.get("lbl") or "").strip()
            if val:
                items.append((val[:12], _short_label(lbl, 26)))
        elif isinstance(entry, str) and entry.strip():
            txt = entry.strip()
            if "|" in txt:
                val, lbl = txt.split("|", 1)
                items.append((val.strip()[:12], _short_label(lbl, 26)))
            else:
                parts = txt.split(None, 2)
                if len(parts) >= 2:
                    items.append((parts[0][:12], _short_label(" ".join(parts[1:]), 26)))
                else:
                    items.append((txt[:12], ""))
        if len(items) >= 2:
            break
    return items


def extract_story_stats(story: dict) -> list[tuple[str, str]]:
    """Extract up to 2 verified (value, short_label) stat pairs strictly from story text."""
    explicit = _parse_explicit_stats(story.get("ig_stat_pt"))
    if explicit:
        return explicit

    chunks = [
        story.get("title_pt", ""),
        story.get("brief_pt", ""),
        " ".join(story.get("why_lines") or []),
    ]
    found: list[tuple[str, str]] = []
    seen_nums: set[str] = set()

    def add_stat(val: str, lbl: str, num_key: str | None = None) -> None:
        if len(found) >= 2:
            return
        v = val.strip()
        key = (num_key or re.sub(r"[^\d]", "", v)).strip()
        if not v or not key or len(v) > 10:
            return
        # Skip bare calendar years like 2024..2035
        if re.fullmatch(r"20[2-3]\d", v):
            return
        if key in seen_nums:
            return
        seen_nums.add(key)
        found.append((v, _short_label(lbl, 26)))

    def ctx_label(text: str, start: int, end: int, default: str) -> str:
        window = text[max(0, start - 36) : min(len(text), end + 36)].lower()
        if "seed" in window:
            return "RONDA SEED"
        if "ronda" in window or "investimento" in window or "financiamento" in window:
            return "FINANCIAMENTO"
        if "centro de dados" in window or "campus" in window:
            return "CENTRO DE DADOS"
        if "bastidor" in window:
            return "POR BASTIDOR"
        if "entrada" in window:
            return "TOKENS DE ENTRADA"
        if "saída" in window or "saida" in window:
            return "TOKENS DE SAÍDA"
        return default

    # 1. Currency totals: "25 milhões de dólares", "1,2 biliões de euros"
    for text in chunks:
        for m in re.finditer(
            r"(\d[\d.,]*)\s*(milhões?|milhão|biliões?|bilião|bilhões?|bilhão)\s+de\s+(dólares|euros)",
            text,
            re.I,
        ):
            num = _clean_stat_value(m.group(1))
            scale = _format_scale_word(m.group(2))
            cur = "USD" if "dól" in m.group(3).lower() else "EUR"
            add_stat(f"{num}{scale} {cur}", ctx_label(text, m.start(), m.end(), "INVESTIMENTO"), f"{num}{scale}")

    # 2. API pricing: "0,30 dólares por milhão"
    for text in chunks:
        for m in re.finditer(r"(\d[\d.,]*)\s*(dólares|euros)\s+por\s+milhão", text, re.I):
            num = _clean_stat_value(m.group(1))
            sym = "$" if "dól" in m.group(2).lower() else "€"
            add_stat(f"{sym}{num}/M", ctx_label(text, m.start(), m.end(), "POR MILHÃO"), f"price_{num}")

    # 3. Power / capacity units: "100 MW", "140 kW"
    for text in chunks:
        for m in re.finditer(r"\b(\d[\d.,]*)\s*(MW|GW|kW|TB|GB)\b", text):
            num = _clean_stat_value(m.group(1))
            unit = m.group(2)
            add_stat(f"{num} {unit}", ctx_label(text, m.start(), m.end(), "CAPACIDADE"), f"{num}_{unit.lower()}")

    # 4. Large scale counts: "1 milhão de tokens"
    for text in chunks:
        for m in re.finditer(
            r"(\d[\d.,]*)\s*(milhões?|milhão|biliões?|bilião|bilhões?|bilhão)\s+de\s+([A-Za-zÀ-ÿ-]{3,18})",
            text,
            re.I,
        ):
            noun = m.group(3)
            if noun.lower() in ("dólares", "euros", "kwanzas"):
                continue
            num = _clean_stat_value(m.group(1))
            scale = _format_scale_word(m.group(2))
            add_stat(f"{num}{scale}", noun, f"{num}{scale}_{noun.lower()}")

    # 5. Explicit verified counts with clear nouns
    noun_pat = (
        r"(mais de\s+)?(\d{1,3}(?:\.\d{3})+|\b[2-9]\d{2}\b)\s+"
        r"(skills(?:\s+falsas)?|profissionais|decisões(?:\s+(?:médicas|clínicas))?|"
        r"pesquisas|casos|utilizadores|empresas|modelos|escolas|clientes|países|agentes)"
    )
    for text in chunks:
        for m in re.finditer(noun_pat, text, re.I):
            plus = "+" if m.group(1) else ""
            num = _clean_stat_value(m.group(2))
            noun = re.sub(r"\s+", " ", m.group(3)).strip()
            if re.fullmatch(r"20[2-3]\d", num):
                continue
            add_stat(f"{num}{plus}", noun, num)

    # 6. Fallback percentages: "83%", "3.000%", "508%", "menos de 2%", "<2%"
    if len(found) < 2:
        for text in chunks:
            for m in re.finditer(
                r"(menos\s+de\s+|<\s*|mais\s+de\s+|\+)?(\d[\d.,]*)\s*%",
                text,
                re.I,
            ):
                prefix_raw = (m.group(1) or "").lower().strip()
                if prefix_raw.startswith("menos") or prefix_raw == "<":
                    prefix = "<"
                elif prefix_raw.startswith("mais") or prefix_raw == "+":
                    prefix = "+"
                else:
                    prefix = ""
                num = _clean_stat_value(m.group(2))
                after = re.match(r"\s+(?:de|dos|das|do|da|em)?\s*([A-Za-zÀ-ÿ-]{3,20}(?:\s+[A-Za-zÀ-ÿ-]{3,16})?)", text[m.end() :])
                lbl = ctx_label(text, m.start(), m.end(), after.group(1) if after else "TAXA")
                add_stat(f"{prefix}{num}%", lbl, f"pct_{num}")

    # 7. Fallback written scale counts: "um milhão de transacções", "mil milhões de utilizadores"
    if len(found) < 2:
        for text in chunks:
            for m in re.finditer(
                r"\b(um|uma|mil)\s+(milhão|milhões)\s+de\s+([A-Za-zÀ-ÿ-]{3,18})",
                text,
                re.I,
            ):
                noun = m.group(3)
                if noun.lower() in ("dólares", "euros", "kwanzas"):
                    continue
                is_billion = m.group(1).lower() == "mil"
                val = "1B" if is_billion else "1M"
                add_stat(val, noun, f"{val}_{noun.lower()}")

    # 8. Fallback bare currency amounts: "30 dólares", "500 euros"
    if len(found) < 2:
        for text in chunks:
            for m in re.finditer(
                r"\b(\d[\d.,]*)\s*(dólares|euros)\b(?!\s+por\s+milhão)",
                text,
                re.I,
            ):
                num = _clean_stat_value(m.group(1))
                sym = "$" if "dól" in m.group(2).lower() else "€"
                add_stat(f"{sym}{num}", ctx_label(text, m.start(), m.end(), "CUSTO"), f"cur_{num}")

    return found


def assign_story_layouts(stories: list[dict]) -> list[str]:
    """Deterministically assign balanced Riso layouts with zero back-to-back repeats."""
    counts = {name: 0 for name in LAYOUT_ORDER}
    assigned: list[str] = []
    total = len(stories)
    max_quota = max(1, (total + len(LAYOUT_ORDER) - 1) // len(LAYOUT_ORDER))

    for idx, story in enumerate(stories):
        prev = assigned[-1] if assigned else None
        is_first = idx == 0
        is_last = idx == total - 1 and total > 1

        explicit = str(story.get("ig_layout") or "").strip().lower()
        if explicit in LAYOUT_ORDER:
            chosen = explicit
        elif is_first:
            # Open on light cream right after the Deep Navy Cover.
            chosen = "gazeta"
        else:
            stats = extract_story_stats(story)
            aspect = story.get("photo_aspect") or 0
            has_stat = bool(stats)
            is_wide = aspect >= 1.65

            eligible = [name for name in LAYOUT_ORDER if name != prev]
            if is_last and len(eligible) > 1 and "frontpage" in eligible:
                # Avoid Navy -> Navy right before the Deep Navy CTA.
                eligible = [name for name in eligible if name != "frontpage"]

            def score(name: str) -> tuple[int, float, int]:
                over = 1 if counts[name] >= max_quota else 0
                affinity = 0.0
                if has_stat:
                    if name == "cartaz":
                        affinity = 0.7
                    elif name == "gazeta":
                        affinity = 0.5
                elif is_wide:
                    if name == "blueprint":
                        affinity = 0.7
                    elif name == "frontpage":
                        affinity = 0.5
                return (over, counts[name] - affinity, LAYOUT_ORDER.index(name))

            chosen = min(eligible, key=score)

        counts[chosen] += 1
        assigned.append(chosen)
        story["resolved_layout"] = chosen
        story["resolved_stats"] = extract_story_stats(story)

    return assigned


def highlight_lead_words(title: str, n_words: int = 3) -> str:
    """Wrap the leading words of a headline in a yellow Riso highlighter span."""
    words = title.strip().split()
    if len(words) <= 2:
        return f'<span class="hl-mark">{esc(title)}</span>'
    lead_words: list[str] = []
    for w in words[: max(2, n_words)]:
        candidate = " ".join(lead_words + [w])
        if len(candidate) <= 30 or not lead_words:
            lead_words.append(w)
        else:
            break
    rest_words = words[len(lead_words) :]
    if not rest_words:
        return f'<span class="hl-mark">{esc(title)}</span>'
    return f'<span class="hl-mark">{esc(" ".join(lead_words))}</span> {esc(" ".join(rest_words))}'


def _progress_dots_html(active_idx: int, total_slides: int, light: bool = False) -> str:
    cls = "dots dots-light" if light else "dots"
    spans = "".join(
        f'<span class="dot{" on" if i == active_idx else ""}"></span>'
        for i in range(1, total_slides + 1)
    )
    return f'<div class="{cls}" aria-hidden="true">{spans}</div>'


def _render_editorial_img(story: dict, contain_wide: bool = False) -> str:
    """Render a story's image, using contain over dark matte for banner graphics when requested."""
    uri = story.get("photo_uri")
    if not uri:
        return ""
    aspect = story.get("photo_aspect")
    if contain_wide and aspect is not None and (aspect >= 1.65 or aspect < 1.15):
        return f'<img class="img-contain" src="{uri}" alt="">'
    return render_framed_img(story)


def base_styles(font_faces: str, width: int, height: int) -> str:
    return f"""<style>
{font_faces}
:root{{--paper:#f4eedf;--paper2:#fffaf0;--navy:#12204a;--navy2:#33406a;--blue:#0078bf;--blue-t:#005b93;--yel:#ffe800;--pink:#ff48b0;--sans:'Kanda Sans',system-ui,sans-serif;--mono:'Kanda Mono',ui-monospace,monospace;--cond:'Kanda Cond','Arial Narrow',Impact,sans-serif}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{width}px;height:{height}px;overflow:hidden;background:var(--paper);background-image:{GRAIN_BG};color:var(--navy);font-family:var(--sans);-webkit-font-smoothing:antialiased}}
.slide{{position:relative;width:{width}px;height:{height}px;display:flex;flex-direction:column;overflow:hidden}}
.chip{{display:inline-block;background:var(--yel);color:var(--navy);padding:8px 16px;font:700 21px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;transform:rotate(-1deg);border:2px solid var(--navy);box-shadow:4px 4px 0 var(--pink)}}
.reg-pill{{display:inline-block;background:var(--navy);color:var(--yel);padding:8px 14px;font:700 20px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.num-badge{{display:inline-block;background:var(--yel);color:var(--navy);border:2px solid var(--navy);padding:7px 14px;font:700 21px/1 var(--mono);letter-spacing:.05em}}
.img-wrap{{position:relative;overflow:hidden;background:#12204a}}
.img-cover{{display:block;width:100%;height:100%;object-fit:cover;object-position:center 15%}}
.img-blur{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;filter:blur(22px) brightness(0.45);transform:scale(1.12)}}
.img-contain{{position:relative;z-index:1;display:block;width:100%;height:100%;object-fit:contain}}
.why-box{{background:var(--paper2);border:3px solid var(--navy);padding:18px 22px}}
.why-lbl{{font:700 16px/1.1 var(--mono);letter-spacing:.08em;text-transform:uppercase;margin-bottom:6px}}
.why-txt{{font:600 25px/1.34 var(--sans);color:var(--navy)}}
.dots{{display:flex;gap:7px;align-items:center}}
.dot{{width:12px;height:12px;border:2px solid var(--navy);background:transparent}}
.dot.on{{background:var(--pink);width:26px}}
.dots-light .dot{{border-color:#fffaf0}}
.dots-light .dot.on{{background:var(--yel);border-color:var(--navy)}}
.knot-ring{{display:flex;align-items:center;justify-content:center;border-radius:50%;background:var(--paper2);border:3px solid var(--navy);flex:none}}
</style>"""


def render_story_frontpage_html(edition: dict, story: dict, total: int, font_faces: str) -> str:
    acc = story_accent(story)
    title = story["title_pt"]
    if len(title) > 74:
        h_size = 62
    elif len(title) > 58:
        h_size = 68
    else:
        h_size = 74
    summary = compact_summary(story, max_chars=235)
    why_text = compact_why(story, max_chars=160)
    img_h = compute_photo_height(story.get("photo_aspect"), 1000, 530, 650, 580)

    try:
        is_last = int(str(story["num"]).strip()) == total
    except (TypeError, ValueError):
        is_last = False

    if story.get("photo_uri"):
        feature_media = f'<div class="hero-img img-wrap">{render_framed_img(story)}</div>'
    else:
        feature_media = (
            f'<div class="hero-fallback">'
            f'<div class="hf-num">#{esc(story["num"])}</div>'
            f'<div class="hf-src">FONTE · {esc(story["source_cap_pt"])}</div>'
            f"</div>"
        )

    source_meta = f'<div class="brief-meta">{esc(story["source_cap_pt"])}</div>' if story.get("source_cap_pt") else ""
    feature_card = (
        f'<div class="feature-card" style="box-shadow:10px 10px 0 {acc}">'
        f"{feature_media}"
        f'<div class="brief-panel">'
        f'<p class="brief">{esc(summary)}</p>'
        f"{source_meta}"
        f"</div></div>"
    )

    why_block = ""
    if why_text:
        why_block = (
            f'<div class="why-box" style="border-left:12px solid {acc};box-shadow:9px 9px 0 {acc}">'
            f'<span class="why-tag" style="background:{acc}">NOTA KANDA</span>'
            f'<div class="why-txt">{esc(why_text)}</div>'
            f"</div>"
        )

    rib_src = f'<span class="rib-src">FONTE · {esc(story["source_name"])}</span>' if story.get("source_name") else ""
    foot_left = (
        '<span class="foot-cta">EDIÇÃO COMPLETA → kandaia.ao/ig</span>'
        if is_last
        else "<span>kandaia.ao/ig · @kandaia.ao</span>"
    )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1920)}
<style>
.slide{{justify-content:flex-start;gap:0}}
.masthead{{background:var(--navy);color:#fff;border-top:12px solid var(--yel);padding:148px 38px 24px;display:flex;flex-direction:column;gap:18px;flex:none}}
.top-row{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex:none}}
.brand-lockup{{display:flex;align-items:center;gap:14px}}
.logo-circle{{background:var(--paper);border-radius:50%;padding:7px;border:3px solid var(--yel);box-shadow:4px 4px 0 var(--pink);display:inline-flex;flex:none}}
.brand-meta{{display:flex;flex-direction:column;gap:6px}}
.brand-name{{font:700 32px/.94 var(--cond);color:#fff;letter-spacing:.03em;text-transform:uppercase}}
.eyebrow{{display:inline-block;background:var(--pink);color:#fff;padding:6px 12px;font:700 17px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;width:fit-content}}
.story-num{{background:var(--yel);color:var(--navy);border:3px solid var(--navy);box-shadow:5px 5px 0 var(--pink);padding:10px 18px;font:700 28px/1 var(--mono);letter-spacing:.04em;flex:none}}
.masthead h1{{font-family:var(--cond);font-weight:700;font-size:{h_size}px;line-height:1.04;color:var(--yel);text-shadow:5px 4px 0 var(--pink)}}
.ribbon{{background:var(--yel);color:var(--navy);border-top:4px solid var(--navy);border-bottom:6px solid {acc};padding:12px 38px;display:flex;justify-content:space-between;align-items:center;gap:16px;font:700 22px/1 var(--mono);text-transform:uppercase;letter-spacing:.05em;flex:none}}
.rib-left{{display:flex;align-items:center;gap:12px;min-width:0}}
.rib-reg{{display:inline-block;color:#fff;padding:6px 12px;font:700 20px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;flex:none}}
.rib-date{{white-space:nowrap}}
.rib-src{{white-space:nowrap;flex:none}}
.story-body{{flex:1;min-height:0;padding:24px 36px 26px;display:flex;flex-direction:column;justify-content:center;gap:34px}}
.feature-card{{background:var(--paper2);border:4px solid var(--navy);display:flex;flex-direction:column;overflow:hidden;flex:none}}
.hero-img{{width:100%;height:{img_h}px;flex:none}}
.hero-fallback{{width:100%;background:var(--navy);color:#fff;padding:42px 32px;display:flex;justify-content:space-between;align-items:center;flex:none}}
.hf-num{{font:700 110px/.9 var(--cond);color:var(--yel);text-shadow:5px 5px 0 var(--pink)}}
.hf-src{{font:700 22px/1.3 var(--mono);color:#eef2ff;text-align:right}}
.brief-panel{{padding:24px 26px 26px;border-top:4px solid var(--navy);display:flex;flex-direction:column;gap:12px}}
.brief{{font-size:36px;line-height:1.34;color:var(--navy);font-weight:500}}
.brief-meta{{font:600 19px/1 var(--mono);color:var(--navy2)}}
.why-box{{background:#fff7cc;border:4px solid var(--navy);padding:22px 26px 24px}}
.why-tag{{display:inline-block;color:#fff;padding:7px 14px;font:700 19px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;margin-bottom:10px}}
.why-txt{{font:600 32px/1.33 var(--sans);color:var(--navy)}}
.story-foot{{background:var(--navy);color:#fff;border-top:6px solid var(--yel);padding:18px 36px 176px;display:flex;justify-content:space-between;align-items:center;gap:14px;font:700 22px/1 var(--mono);flex:none}}
.foot-cta{{color:var(--yel)}}
.hash-stamp{{background:var(--yel);color:var(--navy);padding:6px 12px;border:2px solid var(--navy);box-shadow:3px 3px 0 var(--pink);font:700 22px/1 var(--mono);flex:none}}
</style></head><body><div class="slide">
<div class="masthead">
  <div class="top-row">
    <div class="brand-lockup">
      <span class="logo-circle">{STATIC_LOGO_SVG.format(size=54)}</span>
      <div class="brand-meta">
        <span class="brand-name">KANDA IA</span>
        <span class="eyebrow">AI NEWSLETTER · ED. {esc(edition["edition"])}</span>
      </div>
    </div>
    <span class="story-num">{esc(story["num"])} / {total:02d}</span>
  </div>
  <h1>{esc(title)}</h1>
</div>
<div class="ribbon">
  <div class="rib-left">
    <span class="rib-reg" style="background:{acc}">{esc(story["region_pt"])}</span>
    <span class="rib-date">{esc(edition["date_pt"])}</span>
  </div>
  {rib_src}
</div>
<div class="story-body">
  {feature_card}
  {why_block}
</div>
<div class="story-foot">{foot_left}<span class="hash-stamp">#KandaIA</span></div>
</div></body></html>"""


def _story_title_size(title: str, short_px: int, med_px: int, long_px: int) -> int:
    n = len(title)
    if n > 72:
        return long_px
    if n > 54:
        return med_px
    return short_px


def _story_foot_left(story: dict, total: int) -> str:
    try:
        is_last = int(str(story["num"]).strip()) == total
    except (TypeError, ValueError):
        is_last = False
    if is_last:
        return '<span class="foot-cta">EDIÇÃO COMPLETA → kandaia.ao/ig</span>'
    return "<span>kandaia.ao/ig · @kandaia.ao</span>"


def _story_stats(story: dict) -> list[tuple[str, str]]:
    if "resolved_stats" in story:
        return story["resolved_stats"]
    return extract_story_stats(story)


def render_story_gazeta_html(edition: dict, story: dict, total: int, font_faces: str) -> str:
    logo = STATIC_LOGO_SVG.format(size=46)
    title = story["title_pt"]
    h_size = _story_title_size(title, 62, 58, 52)
    summary = compact_summary(story, max_chars=235)
    why_text = compact_why(story, max_chars=160)
    stats = _story_stats(story)
    img_h = compute_photo_height(story.get("photo_aspect"), 976, 480, 600, 560)

    ticket_html = ""
    if stats:
        val, lbl = stats[0]
        v_fs = 52 if len(val) <= 7 else 42
        lbl_html = f"<span>{esc(lbl)}</span>" if lbl else ""
        ticket_html = f'<div class="ticket"><b style="font-size:{v_fs}px">{esc(val)}</b>{lbl_html}</div>'

    if story.get("photo_uri"):
        photo_inner = f'<div class="photo-box">{render_framed_img(story)}</div>{ticket_html}'
    else:
        photo_inner = (
            f'<div class="photo-fallback"><b>#{esc(story["num"])}</b>'
            f'<span>FONTE · {esc(story["source_name"].upper())}</span></div>'
        )

    why_block = ""
    if why_text:
        why_block = (
            '<div class="nota-blue">'
            '<span class="nota-tag">NOTA KANDA</span>'
            f'<p class="nota-txt">{esc(why_text)}</p>'
            "</div>"
        )

    src_parts = [p.strip() for p in story.get("source_cap_pt", "").split(" · ") if p.strip()]
    src_left = f"FONTE · {esc(src_parts[0].upper())}" if src_parts else ""
    src_right = esc(src_parts[1].upper()) if len(src_parts) > 1 else ""

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1920)}
<style>
.slide{{padding:156px 52px 186px;justify-content:space-between}}
.top-rules{{border-top:6px solid var(--navy);border-bottom:2px solid var(--navy);height:12px;margin-bottom:24px}}
.masthead{{display:flex;align-items:center;justify-content:space-between;margin-bottom:26px}}
.mh-l{{display:flex;align-items:center;gap:16px}}
.mh-brand{{font:700 24px/1 var(--mono);letter-spacing:.08em;color:var(--navy)}}
.mh-sub{{font:700 18px/1 var(--mono);color:var(--blue-t);margin-top:6px;letter-spacing:.05em}}
.pg-badge{{background:var(--yel);border:3px solid var(--navy);box-shadow:5px 5px 0 var(--blue);padding:10px 18px;font:700 24px/1 var(--mono);color:var(--navy)}}
.kicker-row{{display:flex;align-items:center;gap:14px;margin-bottom:14px}}
.kicker-pill{{background:var(--blue);color:#fff;padding:7px 16px;font:700 20px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.kicker-sub{{font:700 19px/1 var(--mono);color:var(--navy2);letter-spacing:.05em;text-transform:uppercase}}
h1{{font:800 {h_size}px/1.05 var(--cond);color:var(--navy);text-transform:uppercase;margin-bottom:26px}}
.hl-mark{{background:linear-gradient(transparent 58%,var(--yel) 58%,var(--yel) 95%,transparent 95%);padding:0 6px 0 2px;-webkit-box-decoration-break:clone;box-decoration-break:clone}}
.photo-stage{{position:relative;border:4px solid var(--navy);box-shadow:12px 12px 0 var(--blue);background:var(--navy);margin-bottom:28px}}
.photo-box{{height:{img_h}px;overflow:hidden;position:relative}}
.photo-fallback{{background:var(--navy);color:var(--yel);padding:70px 36px;display:flex;justify-content:space-between;align-items:center}}
.photo-fallback b{{font:800 108px/.9 var(--cond);text-shadow:5px 5px 0 var(--blue)}}
.photo-fallback span{{font:700 22px/1.3 var(--mono);color:#fffaf0;text-align:right}}
.ticket{{position:absolute;right:-4px;bottom:-4px;background:var(--yel);border:4px solid var(--navy);padding:12px 20px;box-shadow:-6px -6px 0 var(--blue);display:flex;align-items:center;gap:12px;z-index:3;max-width:460px}}
.ticket b{{font:800 52px/.92 var(--cond);color:var(--navy);white-space:nowrap}}
.ticket span{{font:700 16px/1.15 var(--mono);color:var(--navy);text-transform:uppercase;max-width:16ch}}
.src-bar{{font:700 19px/1 var(--mono);color:var(--blue-t);letter-spacing:.05em;border-bottom:2px solid var(--navy);padding-bottom:13px;margin-bottom:20px;display:flex;justify-content:space-between;gap:12px}}
.summary{{font:500 30px/1.38 var(--sans);color:var(--navy);margin-bottom:28px}}
.nota-blue{{background:var(--blue);background-image:radial-gradient(rgba(18,32,74,.18) 2px,transparent 2px);background-size:18px 18px;border:4px solid var(--navy);box-shadow:11px 11px 0 var(--yel);padding:24px 28px 26px;color:#fff}}
.nota-tag{{display:inline-block;background:var(--yel);color:var(--navy);border:2px solid var(--navy);font:700 18px/1 var(--mono);letter-spacing:.09em;padding:6px 14px;margin-bottom:11px}}
.nota-txt{{font:600 28px/1.34 var(--sans);color:#fffaf0}}
.colophon{{border-top:4px solid var(--navy);padding-top:16px;display:flex;justify-content:space-between;align-items:center;gap:12px;font:700 21px/1 var(--mono);color:var(--navy)}}
.foot-cta{{color:var(--blue-t)}}
.hash{{background:var(--navy);color:var(--yel);padding:7px 14px;font:700 20px/1 var(--mono);flex:none}}
</style></head><body><div class="slide">
  <div>
    <div class="top-rules"></div>
    <div class="masthead">
      <div class="mh-l">
        <div class="knot-ring" style="width:64px;height:64px">{logo}</div>
        <div>
          <div class="mh-brand">KANDA IA</div>
          <div class="mh-sub">AI NEWSLETTER · ED. {esc(edition["edition"])} · {esc(edition["date_pt"].upper())}</div>
        </div>
      </div>
      <div class="pg-badge">{esc(story["num"])} / {total:02d}</div>
    </div>
    <div class="kicker-row">
      <span class="kicker-pill">{esc(story["region_pt"])}</span>
      <span class="kicker-sub">{esc(story["source_name"])}</span>
    </div>
    <h1>{highlight_lead_words(title)}</h1>
    <div class="photo-stage">{photo_inner}</div>
    <div class="src-bar"><span>{src_left}</span><span>{src_right}</span></div>
    <p class="summary">{esc(summary)}</p>
    {why_block}
  </div>
  <div class="colophon">{_story_foot_left(story, total)}<span class="hash">#KandaIA</span></div>
</div></body></html>"""


def render_story_cartaz_html(edition: dict, story: dict, total: int, font_faces: str) -> str:
    logo = STATIC_LOGO_SVG.format(size=46)
    title = story["title_pt"]
    h_size = _story_title_size(title, 66, 60, 52)
    summary = compact_summary(story, max_chars=225)
    why_text = compact_why(story, max_chars=155)
    stats = _story_stats(story)
    img_h = compute_photo_height(story.get("photo_aspect"), 924, 480, 610, 550)

    if stats:
        val, lbl = stats[0]
        num_fs = 136 if len(val) <= 6 else (112 if len(val) <= 8 else 96)
        pill_html = f'<div class="big-pill">{esc(lbl)}</div>' if lbl else ""
        stat_row = f'<div class="big-row"><div class="big-num" style="font-size:{num_fs}px">{esc(val)}</div>{pill_html}</div>'
    else:
        stat_row = (
            f'<div class="big-row"><div class="big-num" style="font-size:126px">#{esc(story["num"])}</div>'
            f'<div class="big-pill">{esc(story["region_pt"].upper())} · ED. {esc(edition["edition"])}</div></div>'
        )

    if story.get("photo_uri"):
        media_html = f'<div class="photo-box">{render_framed_img(story)}</div>'
    else:
        media_html = f'<div class="photo-fallback"><b>#{esc(story["num"])}</b><span>{esc(story["source_cap_pt"].upper())}</span></div>'

    why_block = ""
    if why_text:
        why_block = f'<div><span class="nota-tag">NOTA KANDA</span><p class="nota-txt">{esc(why_text)}</p></div>'

    src_parts = [p.strip() for p in story.get("source_cap_pt", "").split(" · ") if p.strip()]
    src_line = f"FONTE · {esc(src_parts[0].upper())}" if src_parts else ""
    src_tag = esc(src_parts[1].upper()) if len(src_parts) > 1 else f"#{esc(story['num'])}"

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1920)}
<style>
html,body{{background:var(--yel);background-image:{GRAIN_BG}}}
.upper{{padding:156px 52px 44px;flex:1;display:flex;flex-direction:column;justify-content:center;gap:34px;background-image:radial-gradient(rgba(18,32,74,.10) 2px,transparent 2px);background-size:20px 20px}}
.top-bar{{display:flex;align-items:center;justify-content:space-between;margin-bottom:26px}}
.tb-l{{display:flex;align-items:center;gap:14px}}
.tag-navy{{background:var(--navy);color:#fff;padding:8px 16px;font:700 20px/1 var(--mono);letter-spacing:.06em}}
.tag-pink{{background:var(--pink);color:var(--navy);border:3px solid var(--navy);padding:7px 16px;font:700 20px/1 var(--mono);letter-spacing:.06em;box-shadow:4px 4px 0 var(--navy);text-transform:uppercase}}
.poster-head{{padding-bottom:24px;border-bottom:4px dashed var(--navy)}}
.big-row{{display:flex;align-items:flex-end;gap:22px;margin-bottom:14px}}
.big-num{{font:800 132px/.84 var(--cond);color:var(--navy);text-shadow:8px 8px 0 var(--pink);white-space:nowrap}}
.big-pill{{background:var(--navy);color:var(--yel);font:700 18px/1.22 var(--mono);letter-spacing:.06em;padding:10px 16px;margin-bottom:8px;max-width:26ch}}
h1{{font:800 {h_size}px/1.04 var(--cond);color:var(--navy);text-transform:uppercase}}
.clip-wrap{{position:relative;margin-top:8px}}
.tape{{position:absolute;top:-18px;left:44px;width:176px;height:38px;background:var(--pink);border:3px solid var(--navy);transform:rotate(-3.5deg);z-index:3}}
.clip-card{{background:var(--paper2);border:4px solid var(--navy);box-shadow:14px 14px 0 var(--navy);padding:22px 22px 26px}}
.photo-box{{height:{img_h}px;border:3px solid var(--navy);overflow:hidden;background:#e6dfd0;position:relative}}
.photo-fallback{{background:var(--navy);color:var(--yel);padding:64px 30px;border:3px solid var(--navy);display:flex;justify-content:space-between;align-items:center}}
.photo-fallback b{{font:800 100px/.9 var(--cond);text-shadow:5px 5px 0 var(--pink)}}
.photo-fallback span{{font:700 20px/1.3 var(--mono);color:#fffaf0;text-align:right}}
.clip-meta{{margin-top:16px;padding-bottom:12px;border-bottom:3px dashed var(--navy);display:flex;justify-content:space-between;gap:10px;font:700 18px/1 var(--mono);color:var(--navy2)}}
.clip-summary{{margin-top:14px;font:500 28px/1.38 var(--sans);color:var(--navy)}}
.bottom-navy{{background:var(--navy);border-top:8px solid var(--pink);padding:30px 52px 186px;color:#fffaf0;display:flex;flex-direction:column;gap:20px;flex:none}}
.nota-tag{{display:inline-block;background:var(--pink);color:var(--navy);border:2px solid var(--yel);font:700 18px/1 var(--mono);letter-spacing:.08em;padding:7px 14px;margin-bottom:12px;transform:rotate(-1.5deg)}}
.nota-txt{{font:600 28px/1.34 var(--sans);color:#fffaf0}}
.foot{{border-top:2px solid rgba(255,232,0,.38);padding-top:16px;display:flex;justify-content:space-between;align-items:center;gap:12px;font:700 21px/1 var(--mono);color:var(--yel)}}
.foot-cta{{color:var(--yel)}}
.hash{{background:var(--yel);color:var(--navy);padding:6px 14px;font:700 20px/1 var(--mono);flex:none}}
</style></head><body><div class="slide">
  <div class="upper">
    <div>
      <div class="top-bar">
        <div class="tb-l">
          <div class="knot-ring" style="width:62px;height:62px">{logo}</div>
          <span class="tag-navy">KANDA IA · ED. {esc(edition["edition"])}</span>
        </div>
        <span class="tag-pink">{esc(story["region_pt"])} · {esc(story["num"])}/{total:02d}</span>
      </div>
      <div class="poster-head">
        {stat_row}
        <h1>{esc(title)}</h1>
      </div>
    </div>
    <div class="clip-wrap">
      <div class="tape"></div>
      <div class="clip-card">
        {media_html}
        <div class="clip-meta"><span>{src_line}</span><span>{src_tag}</span></div>
        <p class="clip-summary">{esc(summary)}</p>
      </div>
    </div>
  </div>
  <div class="bottom-navy">
    {why_block}
    <div class="foot">{_story_foot_left(story, total)}<span class="hash">#KandaIA</span></div>
  </div>
</div></body></html>"""


def render_story_blueprint_html(edition: dict, story: dict, total: int, font_faces: str) -> str:
    logo = STATIC_LOGO_SVG.format(size=44)
    title = story["title_pt"]
    h_size = _story_title_size(title, 58, 54, 48)
    summary = compact_summary(story, max_chars=225)
    why_text = compact_why(story, max_chars=155)
    img_h = compute_photo_height(story.get("photo_aspect"), 952, 460, 520, 495)

    if story.get("photo_uri"):
        media_html = f'<div class="photo-frame">{_render_editorial_img(story, contain_wide=True)}</div>'
    else:
        media_html = (
            f'<div class="photo-fallback"><b>#{esc(story["num"])}</b>'
            f'<span>FONTE · {esc(story["source_cap_pt"].upper())}</span></div>'
        )

    why_block = ""
    if why_text:
        why_block = (
            '<div class="nota-ribbon">'
            '<span class="nota-tag">NOTA KANDA</span>'
            f'<p class="nota-txt">{esc(why_text)}</p>'
            "</div>"
        )

    ruler_ticks = "".join(
        '<span class="lg"></span>' if i % 5 == 2 else "<span></span>" for i in range(20)
    )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1920)}
<style>
html,body{{background:var(--blue);background-image:none}}
.slide{{background:var(--blue);background-image:radial-gradient(rgba(255,255,255,.26) 1.6px,transparent 1.6px),linear-gradient(to right,rgba(255,255,255,.07) 1px,transparent 1px),linear-gradient(to bottom,rgba(255,255,255,.07) 1px,transparent 1px);background-size:30px 30px,120px 120px,120px 120px}}
.left-ruler{{position:absolute;top:0;bottom:0;left:0;width:34px;background:var(--navy);border-right:4px solid var(--yel);display:flex;flex-direction:column;justify-content:space-around;align-items:center;padding:170px 0 190px;z-index:2}}
.left-ruler span{{width:14px;height:3px;background:rgba(255,232,0,.65)}}
.left-ruler span.lg{{width:22px;height:4px;background:var(--pink)}}
.inner{{padding:156px 52px 186px 76px;flex:1;display:flex;flex-direction:column;justify-content:space-between}}
.hdr{{display:flex;align-items:center;justify-content:space-between;margin-bottom:24px}}
.hdr-l{{display:flex;align-items:center;gap:14px}}
.hdr-txt{{color:#fffaf0;font:700 22px/1 var(--mono);letter-spacing:.07em}}
.hdr-sub{{color:var(--yel);font:700 17px/1 var(--mono);margin-top:6px;letter-spacing:.06em;text-transform:uppercase}}
.pink-num{{background:var(--pink);color:var(--navy);border:3px solid var(--navy);box-shadow:5px 5px 0 var(--yel);padding:10px 18px;font:700 23px/1 var(--mono)}}
.photo-block{{margin-bottom:24px}}
.photo-frame{{border:5px solid #fffaf0;box-shadow:12px 12px 0 var(--navy);background:#0c1724;width:952px;height:{img_h}px;overflow:hidden;position:relative}}
.photo-fallback{{border:5px solid #fffaf0;box-shadow:12px 12px 0 var(--navy);background:var(--navy);color:var(--yel);padding:70px 36px;display:flex;justify-content:space-between;align-items:center}}
.photo-fallback b{{font:800 100px/.9 var(--cond);text-shadow:5px 5px 0 var(--pink)}}
.photo-fallback span{{font:700 22px/1.3 var(--mono);color:#fffaf0;text-align:right}}
.src-strip{{margin-top:16px;background:var(--navy);color:var(--yel);border:3px solid #fffaf0;padding:12px 20px;font:700 18px/1 var(--mono);letter-spacing:.06em;display:flex;justify-content:space-between;gap:10px}}
.sheet{{background:var(--paper2);border:4px solid var(--navy);box-shadow:13px 13px 0 var(--pink);padding:34px 38px 36px;display:flex;flex-direction:column;gap:22px;margin-bottom:24px}}
.sheet-top{{display:flex;justify-content:space-between;align-items:center;border-bottom:3px solid var(--navy);padding-bottom:12px;font:700 17px/1 var(--mono);color:var(--blue-t);letter-spacing:.08em;text-transform:uppercase}}
.sheet-top b{{background:var(--navy);color:var(--yel);padding:5px 12px}}
h1{{font:800 {h_size}px/1.05 var(--cond);color:var(--navy);text-transform:uppercase}}
.summary{{font:500 29px/1.38 var(--sans);color:var(--navy)}}
.nota-ribbon{{background:var(--yel);border:3px solid var(--navy);border-left:14px solid var(--pink);padding:20px 24px;display:flex;flex-direction:column;gap:9px}}
.nota-tag{{align-self:flex-start;background:var(--navy);color:var(--yel);font:700 17px/1 var(--mono);letter-spacing:.09em;padding:6px 12px}}
.nota-txt{{font:700 27px/1.34 var(--sans);color:var(--navy)}}
.bp-foot{{display:flex;justify-content:space-between;align-items:center;gap:12px;font:700 21px/1 var(--mono);color:#fffaf0;border-top:3px solid rgba(255,255,255,.45);padding-top:16px}}
.foot-cta{{color:var(--yel)}}
.hash{{background:var(--yel);color:var(--navy);border:2px solid var(--navy);padding:6px 14px;font:700 20px/1 var(--mono);flex:none}}
</style></head><body><div class="slide">
  <div class="left-ruler" aria-hidden="true">{ruler_ticks}</div>
  <div class="inner">
    <div>
      <div class="hdr">
        <div class="hdr-l">
          <div class="knot-ring" style="width:62px;height:62px">{logo}</div>
          <div>
            <div class="hdr-txt">KANDA IA</div>
            <div class="hdr-sub">AI NEWSLETTER · ED. {esc(edition["edition"])} · {esc(story["region_pt"])}</div>
          </div>
        </div>
        <div class="pink-num">{esc(story["num"])} / {total:02d}</div>
      </div>
      <div class="photo-block">
        {media_html}
        <div class="src-strip"><span>FONTE · {esc(story["source_cap_pt"].upper())}</span><span>FIG. {esc(story["num"])}</span></div>
      </div>
      <div class="sheet">
        <div class="sheet-top"><span>{esc(edition["date_pt"])}</span><b>{esc(story["region_pt"])}</b></div>
        <h1>{esc(title)}</h1>
        <p class="summary">{esc(summary)}</p>
        {why_block}
      </div>
    </div>
    <div class="bp-foot">{_story_foot_left(story, total)}<span class="hash">#KandaIA</span></div>
  </div>
</div></body></html>"""


def render_story_html(edition: dict, story: dict, total: int, font_faces: str) -> str:
    layout = story.get("resolved_layout") or "frontpage"
    if layout == "gazeta":
        return render_story_gazeta_html(edition, story, total, font_faces)
    if layout == "cartaz":
        return render_story_cartaz_html(edition, story, total, font_faces)
    if layout == "blueprint":
        return render_story_blueprint_html(edition, story, total, font_faces)
    return render_story_frontpage_html(edition, story, total, font_faces)


_PT_WEEKDAYS_SHORT = ("SEG", "TER", "QUA", "QUI", "SEX", "SÁB", "DOM")
_PT_MONTHS_SHORT = ("JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ")


def _parse_cover_date(edition: dict) -> dict[str, str]:
    raw_pt = str(edition.get("date_pt", "") or "").strip()
    parts = [p.strip(".,") for p in raw_pt.split() if p.strip(".,")]
    if len(parts) >= 4:
        return {
            "day_short": parts[0].upper(),
            "day_month": f"{parts[1]} {parts[2]}".upper(),
            "year": parts[3],
        }
    if len(parts) == 3:
        day_short = ""
        try:
            d = dt_date.fromisoformat(str(edition.get("date", "") or "").strip())
            day_short = _PT_WEEKDAYS_SHORT[d.weekday()]
        except ValueError:
            pass
        return {
            "day_short": day_short,
            "day_month": f"{parts[0]} {parts[1]}".upper(),
            "year": parts[2],
        }
    try:
        d = dt_date.fromisoformat(str(edition.get("date", "") or "").strip())
        return {
            "day_short": _PT_WEEKDAYS_SHORT[d.weekday()],
            "day_month": f"{d.day} {_PT_MONTHS_SHORT[d.month - 1]}",
            "year": str(d.year),
        }
    except ValueError:
        return {
            "day_short": "",
            "day_month": raw_pt.upper(),
            "year": "",
        }


def render_carousel_cover_html(edition: dict, font_faces: str, channel: str = "ig") -> str:
    stories = edition["stories"]
    count = len(stories)
    ed_num = str(edition["edition"])
    dt = _parse_cover_date(edition)
    lock_yr = " ".join(x for x in (dt["day_short"], dt["year"]) if x)
    lead = stories[0] if stories else None
    subs = stories[1:3]
    cover_handle = (
        "linkedin.com/company/kandaia · kandaia.ao"
        if channel == "linkedin"
        else "@kandaia.ao · kandaia.ao/ig"
    )

    lead_html = ""
    if lead:
        lead_acc = story_accent(lead)
        lead_title = lead["title_pt"]
        lead_fs = 39 if len(lead_title) > 72 else 44
        if lead.get("photo_uri"):
            lead_media = f'<div class="lead-img img-wrap">{render_framed_img(lead)}</div>'
        else:
            lead_media = (
                f'<div class="lead-fallback">'
                f'<span class="lf-num">#{esc(lead["num"])}</span>'
                f'<span class="lf-src">{esc(lead["source_name"])}</span>'
                f"</div>"
            )
        src_html = f'<span class="lead-src">{esc(lead["source_name"])}</span>' if lead.get("source_name") else ""
        lead_html = (
            f'<div class="lead-card" style="box-shadow:9px 9px 0 {lead_acc}">'
            f"{lead_media}"
            f'<div class="lead-copy">'
            f'<div class="lead-meta">'
            f'<div class="lead-tags">'
            f'<span class="m-num">{esc(lead["num"])}</span>'
            f'<span class="m-reg" style="color:{lead_acc}">{esc(lead["region_pt"])}</span>'
            f"</div>"
            f"{src_html}"
            f"</div>"
            f'<p class="l-title" style="font-size:{lead_fs}px">{esc(lead_title)}</p>'
            f"</div></div>"
        )

    sub_grid_html = ""
    if subs:
        cols = "1fr 1fr" if len(subs) == 2 else "1fr"
        sub_cards = []
        for s in subs:
            acc = story_accent(s)
            stitle = s["title_pt"]
            s_fs = 25 if len(stitle) > 70 else 28
            sub_media = (
                f'<div class="sub-img img-wrap">{render_framed_img(s)}</div>'
                if s.get("photo_uri")
                else ""
            )
            sub_cards.append(
                f'<div class="sub-card" style="box-shadow:7px 7px 0 {acc}">'
                f"{sub_media}"
                f'<div class="sub-copy">'
                f'<div class="sub-meta">'
                f'<span class="s-num">{esc(s["num"])}</span>'
                f'<span class="s-reg" style="color:{acc}">{esc(s["region_pt"])}</span>'
                f"</div>"
                f'<p class="s-title" style="font-size:{s_fs}px">{esc(stitle)}</p>'
                f"</div></div>"
            )
        sub_grid_html = f'<div class="sub-grid" style="grid-template-columns:{cols}">{"".join(sub_cards)}</div>'

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
.slide{{justify-content:flex-start;gap:0}}
.masthead{{background:var(--navy);color:#fff;border-top:12px solid var(--yel);padding:22px 54px 20px;display:flex;flex-direction:column;gap:14px;flex:none}}
.top-row{{display:flex;align-items:center;gap:18px;max-width:760px;flex:none}}
.logo-circle{{background:var(--paper);border-radius:50%;padding:8px;border:3px solid var(--yel);box-shadow:4px 4px 0 var(--pink);display:inline-flex;flex:none}}
.brand-meta{{display:flex;flex-direction:column;gap:6px;flex:none}}
.brand-name{{font:700 36px/.92 var(--cond);color:#fff;letter-spacing:.03em;text-transform:uppercase}}
.eyebrow{{display:inline-block;background:var(--pink);color:#fff;padding:6px 12px;font:700 17px/1 var(--mono);letter-spacing:.07em;text-transform:uppercase;width:fit-content}}
.top-rule{{width:4px;height:66px;background:var(--yel);flex:none;margin:0 4px}}
.issue-lockup{{display:flex;align-items:stretch;gap:12px;flex:none}}
.lock-date{{background:var(--yel);color:var(--navy);border:3px solid var(--navy);box-shadow:5px 5px 0 var(--pink);padding:7px 15px 4px;font:700 64px/.9 var(--cond);text-transform:uppercase;letter-spacing:.01em;display:flex;align-items:center;white-space:nowrap}}
.lock-stack{{display:flex;flex-direction:column;justify-content:space-between;gap:5px}}
.lock-ed{{background:var(--pink);color:var(--yel);padding:5px 12px 3px;font:700 36px/.95 var(--cond);text-transform:uppercase;letter-spacing:.02em;white-space:nowrap;border:2px solid var(--yel)}}
.lock-yr{{font:700 16px/1 var(--mono);color:#fff;letter-spacing:.08em;text-transform:uppercase;white-space:nowrap;padding-left:2px}}
.cover-title{{display:flex;flex-direction:column;gap:8px;align-items:flex-start;margin:0}}
.cover-kicker{{font:500 42px/1.05 var(--sans);color:var(--paper);letter-spacing:.01em;white-space:nowrap}}
.cover-main{{display:flex;align-items:center;gap:16px;white-space:nowrap}}
.cover-cond{{font:700 102px/.9 var(--cond);color:var(--yel);text-transform:uppercase;text-shadow:7px 5px 0 var(--pink)}}
.cover-stamp{{display:inline-block;background:var(--pink);color:var(--yel);padding:6px 18px 2px;border:3px solid var(--yel);box-shadow:6px 6px 0 var(--yel);transform:rotate(-1.8deg);font:700 96px/.92 var(--cond);text-transform:uppercase;flex:none}}
.ribbon{{background:var(--yel);color:var(--navy);border-top:4px solid var(--navy);border-bottom:6px solid var(--pink);padding:11px 54px;display:flex;justify-content:space-between;align-items:center;font:700 23px/1 var(--mono);text-transform:uppercase;letter-spacing:.06em;flex:none}}
.body{{flex:1;min-height:0;padding:18px 48px 20px;display:flex;flex-direction:column;justify-content:space-between;gap:15px}}
.lead-card{{background:var(--paper2);border:3px solid var(--navy);display:flex;flex-direction:column;overflow:hidden;flex:none}}
.lead-img{{width:100%;height:290px;flex:none}}
.lead-fallback{{background:var(--navy);color:#fff;padding:28px 24px;display:flex;justify-content:space-between;align-items:center}}
.lf-num{{font:700 72px/.9 var(--cond);color:var(--yel);text-shadow:4px 4px 0 var(--pink)}}
.lf-src{{font:700 18px/1 var(--mono);color:#eef2ff}}
.lead-copy{{padding:14px 20px 16px;border-top:3px solid var(--navy);display:flex;flex-direction:column;gap:8px}}
.lead-meta{{display:flex;justify-content:space-between;align-items:center;gap:12px}}
.lead-tags{{display:flex;align-items:center;gap:10px}}
.m-num{{background:var(--navy);color:var(--yel);padding:5px 10px;font:700 22px/1 var(--cond);border:2px solid var(--navy)}}
.m-reg{{font:700 19px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.lead-src{{font:600 17px/1 var(--mono);color:var(--navy2)}}
.l-title{{font:700 44px/1.03 var(--cond);color:var(--navy)}}
.sub-grid{{display:grid;gap:20px;flex:1;min-height:0}}
.sub-card{{background:var(--paper2);border:3px solid var(--navy);display:flex;flex-direction:column;overflow:hidden;min-width:0}}
.sub-img{{width:100%;height:192px;flex:none;border-bottom:3px solid var(--navy)}}
.sub-copy{{padding:12px 16px 14px;display:flex;flex-direction:column;gap:6px;flex:1;justify-content:center}}
.sub-meta{{display:flex;align-items:center;gap:8px}}
.s-num{{background:var(--navy);color:var(--yel);padding:4px 8px;font:700 19px/1 var(--cond)}}
.s-reg{{font:700 17px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.s-title{{font:700 28px/1.06 var(--cond);color:var(--navy)}}
.cta-row{{display:flex;justify-content:space-between;align-items:center;gap:16px;flex:none}}
.swipe{{background:var(--yel);color:var(--navy);border:3px solid var(--navy);box-shadow:6px 6px 0 var(--pink);padding:13px 20px;font:700 23px/1 var(--mono);text-transform:uppercase;white-space:nowrap}}
.handle{{font:700 22px/1 var(--mono);color:var(--navy);white-space:nowrap}}
</style></head><body><div class="slide">
<div class="masthead">
  <div class="top-row">
    <span class="logo-circle">{STATIC_LOGO_SVG.format(size=60)}</span>
    <div class="brand-meta">
      <span class="brand-name">KANDA IA</span>
      <span class="eyebrow">AI NEWSLETTER</span>
    </div>
    <span class="top-rule" aria-hidden="true"></span>
    <div class="issue-lockup">
      <span class="lock-date">{esc(dt["day_month"])}</span>
      <div class="lock-stack">
        <span class="lock-ed">ED. {esc(ed_num)}</span>
        <span class="lock-yr">{esc(lock_yr)}</span>
      </div>
    </div>
  </div>
  <h1 class="cover-title">
    <span class="cover-kicker">O que se passa no mundo da</span>
    <span class="cover-main">
      <span class="cover-cond">INTELIGÊNCIA</span>
      <span class="cover-stamp">ARTIFICIAL</span>
    </span>
  </h1>
</div>
<div class="ribbon"><span>{esc(edition["date_pt"])} · ED. {esc(ed_num)}</span><span>ANGOLA · ÁFRICA · MUNDO</span></div>
<div class="body">
  {lead_html}
  {sub_grid_html}
  <div class="cta-row">
    <span class="swipe">DESLIZA PARA VER AS {count} →</span>
    <span class="handle">{cover_handle}</span>
  </div>
</div>
</div></body></html>"""


def render_carousel_frontpage_html(
    edition: dict,
    story: dict,
    slide_idx: int,
    total_slides: int,
    font_faces: str,
    channel: str = "ig",
) -> str:
    acc = story_accent(story)
    foot_handle = (
        "linkedin.com/company/kandaia · kandaia.ao"
        if channel == "linkedin"
        else "kandaia.ao/ig · @kandaia.ao"
    )
    title = story["title_pt"]
    if len(title) > 74:
        h_size = 54
    elif len(title) > 58:
        h_size = 58
    else:
        h_size = 64
    summary = compact_summary(story, max_chars=225)
    why_text = compact_why(story, max_chars=155)
    img_h = compute_photo_height(story.get("photo_aspect"), 1080, 490, 545, 515)

    if story.get("photo_uri"):
        media_html = (
            f'<div class="media-band" style="border-bottom:5px solid {acc}">'
            f'<div class="car-img img-wrap">{render_framed_img(story)}</div>'
            f'<div class="car-bar"><span>FONTE · {esc(story["source_cap_pt"])}</span><b>#{esc(story["num"])}</b></div>'
            f"</div>"
        )
    else:
        media_html = (
            f'<div class="car-fallback" style="border-bottom:5px solid {acc}">'
            f'<span class="cf-num">#{esc(story["num"])}</span>'
            f'<span class="cf-src">FONTE · {esc(story["source_cap_pt"])}</span>'
            f"</div>"
        )

    why_block = ""
    if why_text:
        why_block = (
            f'<div class="why-box" style="border-left:10px solid {acc};box-shadow:7px 7px 0 {acc}">'
            f'<span class="why-tag" style="background:{acc}">NOTA KANDA</span>'
            f'<div class="why-txt">{esc(why_text)}</div>'
            f"</div>"
        )

    dots = "".join(
        f'<span class="dot{" on" if i == slide_idx else ""}"></span>'
        for i in range(1, total_slides + 1)
    )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
.slide{{justify-content:flex-start;gap:0}}
.top-bar{{background:var(--navy);color:#fff;border-top:10px solid var(--yel);border-bottom:5px solid {acc};padding:18px 36px;display:flex;align-items:center;flex:none}}
.top-left{{display:flex;align-items:center;gap:12px;max-width:790px}}
.logo-circle{{background:var(--paper);border-radius:50%;padding:6px;border:2px solid var(--yel);box-shadow:3px 3px 0 var(--pink);display:inline-flex;flex:none}}
.reg-pill-acc{{display:inline-block;background:{acc};color:#fff;padding:8px 14px;font:700 19px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.ed-tag{{color:var(--paper);border:2px solid rgba(255,255,255,.38);padding:6px 12px;font:700 18px/1 var(--mono)}}
.media-band{{width:100%;background:var(--navy);flex:none}}
.car-img{{width:100%;height:{img_h}px}}
.car-bar{{background:var(--navy);color:#fff;padding:11px 36px;font:600 18px/1.2 var(--mono);display:flex;justify-content:space-between;align-items:center;gap:10px}}
.car-bar b{{color:var(--yel);flex:none}}
.car-fallback{{width:100%;background:var(--navy);color:#fff;padding:34px 36px;display:flex;justify-content:space-between;align-items:center;flex:none}}
.cf-num{{font:700 84px/.9 var(--cond);color:var(--yel);text-shadow:4px 4px 0 var(--pink)}}
.cf-src{{font:700 19px/1.3 var(--mono);color:#eef2ff}}
.body{{flex:1;min-height:0;padding:22px 36px 24px;display:flex;flex-direction:column;justify-content:space-between;gap:14px}}
h1{{font-family:var(--cond);font-weight:700;font-size:{h_size}px;line-height:.95;color:var(--blue-t);text-shadow:4px 3px 0 rgba(255,232,0,.95)}}
.brief{{font-size:29px;line-height:1.33;color:var(--navy);font-weight:500}}
.why-box{{padding:15px 20px 17px}}
.why-tag{{display:inline-block;color:#fff;padding:5px 12px;font:700 16px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;margin-bottom:8px}}
.why-txt{{font:600 25px/1.32 var(--sans);color:var(--navy)}}
.foot{{display:flex;justify-content:space-between;align-items:center;border-top:3px solid var(--navy);padding-top:12px;flex:none}}
.dots{{display:flex;gap:8px;align-items:center}}
.dot{{width:14px;height:14px;border:2px solid var(--navy);background:transparent}}
.dot.on{{background:var(--pink);width:30px}}
.site-wrap{{display:flex;align-items:center}}
.site{{font:700 20px/1 var(--mono);color:var(--navy)}}
.arr-cue{{background:var(--yel);color:var(--navy);border:2px solid var(--navy);padding:2px 9px;margin-left:10px;font:700 20px/1 var(--mono)}}
</style></head><body><div class="slide">
<div class="top-bar">
  <div class="top-left">
    <span class="logo-circle">{STATIC_LOGO_SVG.format(size=44)}</span>
    <span class="num-badge">{esc(story["num"])} / {len(edition["stories"]):02d}</span>
    <span class="reg-pill-acc">{esc(story["region_pt"])}</span>
    <span class="ed-tag">ED. {esc(edition["edition"])}</span>
  </div>
</div>
{media_html}
<div class="body">
  <h1>{esc(title)}</h1>
  <p class="brief">{esc(summary)}</p>
  {why_block}
  <div class="foot">
    <div class="dots">{dots}</div>
    <span class="site-wrap"><span class="site">{foot_handle}</span><span class="arr-cue">→</span></span>
  </div>
</div>
</div></body></html>"""


def render_carousel_gazeta_html(
    edition: dict,
    story: dict,
    slide_idx: int,
    total_slides: int,
    font_faces: str,
    channel: str = "ig",
) -> str:
    logo = STATIC_LOGO_SVG.format(size=44)
    foot_handle = (
        "linkedin.com/company/kandaia · kandaia.ao"
        if channel == "linkedin"
        else "@kandaia.ao · kandaia.ao/ig"
    )
    title = story["title_pt"]
    h_size = _story_title_size(title, 56, 52, 46)
    summary = compact_summary(story, max_chars=225)
    why_text = compact_why(story, max_chars=155)
    stats = _story_stats(story)
    total_stories = len(edition["stories"])

    src_parts = [p.strip() for p in story.get("source_cap_pt", "").split(" · ") if p.strip()]
    src_left = f"FONTE · {esc(src_parts[0].upper())}" if src_parts else ""
    src_right = esc(src_parts[1].upper()) if len(src_parts) > 1 else ""

    if story.get("photo_uri"):
        photo_html = f'<div class="photo-box">{render_framed_img(story)}</div>'
    else:
        photo_html = (
            f'<div class="photo-fallback"><b>#{esc(story["num"])}</b>'
            f'<span>{esc(story["source_name"].upper())}</span></div>'
        )

    if stats:
        stat_blocks = []
        for s_idx, (val, lbl) in enumerate(stats[:2]):
            if s_idx > 0:
                stat_blocks.append('<div class="stat-rule"></div>')
            v_fs = 76 if len(val) <= 6 else (62 if len(val) <= 8 else 50)
            lbl_html = f'<div class="stat-lbl">{esc(lbl)}</div>' if lbl else ""
            stat_blocks.append(
                f'<div class="stat-block"><div class="stat-num" style="font-size:{v_fs}px">{esc(val)}</div>{lbl_html}</div>'
            )
        mid_html = (
            '<div class="mid-grid">'
            f'<div class="photo-col">{photo_html}<div class="photo-cap"><span>{src_left}</span><span>{src_right}</span></div></div>'
            '<div class="data-panel"><div class="dp-top">EM NÚMEROS</div>'
            + "".join(stat_blocks)
            + "</div></div>"
        )
        photo_h = 430
    else:
        mid_html = (
            '<div class="mid-full">'
            f'<div class="photo-col">{photo_html}<div class="photo-cap"><span>{src_left}</span><span>{src_right}</span></div></div>'
            "</div>"
        )
        photo_h = compute_photo_height(story.get("photo_aspect"), 976, 440, 535, 500)

    why_block = ""
    if why_text:
        why_block = (
            '<div class="nota-card">'
            '<span class="nota-tag">NOTA KANDA</span>'
            f'<p class="nota-txt">{esc(why_text)}</p>'
            "</div>"
        )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
.slide{{padding:40px 52px 34px;justify-content:space-between}}
.top-rules{{border-top:5px solid var(--navy);border-bottom:2px solid var(--navy);height:11px;margin-bottom:18px}}
.masthead{{display:flex;align-items:center;gap:16px;padding-right:235px;margin-bottom:20px}}
.mh-meta{{display:flex;flex-direction:column;gap:5px}}
.mh-brand{{font:700 22px/1 var(--mono);letter-spacing:.08em;color:var(--navy)}}
.mh-sub{{display:flex;align-items:center;gap:10px;font:700 17px/1 var(--mono);letter-spacing:.06em;color:var(--blue-t)}}
.mh-tag{{background:var(--yel);color:var(--navy);border:2px solid var(--navy);padding:3px 10px;font:700 16px/1 var(--mono)}}
.headline-wrap{{margin-bottom:22px;border-bottom:3px solid var(--navy);padding-bottom:18px}}
.kicker-bar{{display:inline-flex;align-items:center;gap:12px;margin-bottom:12px}}
.kicker-pill{{background:var(--blue);color:#fff;padding:5px 14px;font:700 18px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.kicker-date{{font:700 17px/1 var(--mono);color:var(--navy2);letter-spacing:.05em;text-transform:uppercase}}
h1{{font:800 {h_size}px/1.05 var(--cond);color:var(--navy);text-transform:uppercase}}
.hl-mark{{background:linear-gradient(transparent 56%,var(--yel) 56%,var(--yel) 94%,transparent 94%);padding:0 6px 0 2px;-webkit-box-decoration-break:clone;box-decoration-break:clone}}
.mid-grid{{display:grid;grid-template-columns:1.68fr 1fr;gap:24px;align-items:stretch;margin-bottom:22px}}
.mid-full{{margin-bottom:22px}}
.photo-col{{display:flex;flex-direction:column;border:3px solid var(--navy);box-shadow:9px 9px 0 var(--blue);background:var(--navy)}}
.photo-box{{height:{photo_h}px;overflow:hidden;position:relative}}
.photo-fallback{{height:{photo_h}px;background:var(--navy);color:var(--yel);padding:40px 28px;display:flex;flex-direction:column;justify-content:center;gap:12px}}
.photo-fallback b{{font:800 92px/.9 var(--cond);text-shadow:4px 4px 0 var(--blue)}}
.photo-fallback span{{font:700 19px/1.2 var(--mono);color:#fffaf0}}
.photo-cap{{background:var(--navy);color:var(--yel);padding:11px 16px;font:700 15px/1 var(--mono);letter-spacing:.06em;display:flex;justify-content:space-between;align-items:center;gap:8px}}
.data-panel{{background:var(--blue);background-image:radial-gradient(rgba(18,32,74,.20) 2px,transparent 2px);background-size:16px 16px;border:3px solid var(--navy);box-shadow:9px 9px 0 var(--yel);color:#fff;padding:24px 24px;display:flex;flex-direction:column;justify-content:space-between}}
.dp-top{{font:700 16px/1.1 var(--mono);letter-spacing:.09em;color:var(--yel);border-bottom:2px solid rgba(255,255,255,.35);padding-bottom:9px}}
.stat-block{{display:flex;flex-direction:column;gap:6px}}
.stat-num{{font:800 76px/.94 var(--cond);color:#fff;text-shadow:4px 4px 0 var(--navy);letter-spacing:.01em;word-break:break-word}}
.stat-lbl{{font:700 16px/1.22 var(--mono);color:#fffaf0;letter-spacing:.04em;text-transform:uppercase}}
.stat-rule{{height:5px;background:var(--yel);width:100%;margin:4px 0;border:1px solid var(--navy)}}
.summary{{font:500 25px/1.36 var(--sans);color:var(--navy);margin-bottom:18px}}
.nota-card{{background:var(--paper2);border:3px solid var(--navy);border-left:14px solid var(--blue);box-shadow:8px 8px 0 var(--yel);padding:16px 22px 18px}}
.nota-tag{{display:inline-block;background:var(--blue);color:#fff;font:700 15px/1 var(--mono);letter-spacing:.09em;padding:5px 11px;margin-bottom:8px}}
.nota-txt{{font:600 24px/1.33 var(--sans);color:var(--navy)}}
.colophon{{border-top:3px solid var(--navy);padding-top:14px;display:flex;justify-content:space-between;align-items:center;font:700 18px/1 var(--mono);color:var(--navy)}}
.colo-right{{display:flex;align-items:center;gap:14px}}
.colo-num{{background:var(--navy);color:var(--yel);padding:6px 12px;font:700 17px/1 var(--mono)}}
</style></head><body><div class="slide">
  <div>
    <div class="top-rules"></div>
    <div class="masthead">
      <div class="knot-ring" style="width:58px;height:58px">{logo}</div>
      <div class="mh-meta">
        <div class="mh-brand">KANDA IA</div>
        <div class="mh-sub"><span class="mh-tag">ED. {esc(edition["edition"])}</span><span>{esc(edition["date_pt"].upper())}</span></div>
      </div>
    </div>
    <div class="headline-wrap">
      <div class="kicker-bar">
        <span class="kicker-pill">{esc(story["num"])} · {esc(story["region_pt"])}</span>
        <span class="kicker-date">{esc(story["source_name"])}</span>
      </div>
      <h1>{highlight_lead_words(title)}</h1>
    </div>
    {mid_html}
    <p class="summary">{esc(summary)}</p>
    {why_block}
  </div>
  <div class="colophon">
    <span>{foot_handle}</span>
    <div class="colo-right">
      {_progress_dots_html(slide_idx, total_slides, light=False)}
      <span class="colo-num">#{esc(story["num"])} / {total_stories:02d}</span>
    </div>
  </div>
</div></body></html>"""


def render_carousel_cartaz_html(
    edition: dict,
    story: dict,
    slide_idx: int,
    total_slides: int,
    font_faces: str,
    channel: str = "ig",
) -> str:
    logo = STATIC_LOGO_SVG.format(size=42)
    foot_handle = (
        "linkedin.com/company/kandaia · kandaia.ao"
        if channel == "linkedin"
        else "@kandaia.ao · kandaia.ao/ig"
    )
    title = story["title_pt"]
    h_size = _story_title_size(title, 54, 50, 44)
    summary = compact_summary(story, max_chars=215)
    why_text = compact_why(story, max_chars=150)
    stats = _story_stats(story)
    total_stories = len(edition["stories"])
    img_h = compute_photo_height(story.get("photo_aspect"), 928, 430, 515, 480)

    if stats:
        val, lbl = stats[0]
        num_fs = 114 if len(val) <= 6 else (94 if len(val) <= 8 else 78)
        sub_html = f'<span class="big-sub">{esc(lbl)}</span>' if lbl else ""
        stat_block = f'<div class="stat-hero"><div class="big-num" style="font-size:{num_fs}px">{esc(val)}</div>{sub_html}</div>'
    else:
        stat_block = (
            f'<div class="stat-hero"><div class="big-num" style="font-size:108px">#{esc(story["num"])}</div>'
            f'<span class="big-sub">ED. {esc(edition["edition"])}</span></div>'
        )

    if story.get("photo_uri"):
        media_html = f'<div class="photo-box">{render_framed_img(story)}</div>'
    else:
        media_html = f'<div class="photo-fallback"><b>#{esc(story["num"])}</b><span>{esc(story["source_cap_pt"].upper())}</span></div>'

    why_block = ""
    if why_text:
        why_block = f'<div class="nota-row"><span class="nota-pill">NOTA KANDA</span><p class="nota-txt">{esc(why_text)}</p></div>'

    src_parts = [p.strip() for p in story.get("source_cap_pt", "").split(" · ") if p.strip()]
    src_line = f"FONTE · {esc(src_parts[0].upper())}" if src_parts else ""
    src_tag = esc(src_parts[1].upper()) if len(src_parts) > 1 else f"#{esc(story['num'])}"

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
html,body{{background:var(--yel);background-image:{GRAIN_BG}}}
.halftone-top{{height:18px;width:100%;background:radial-gradient(var(--navy) 3px,transparent 3px);background-size:12px 12px;opacity:.24;flex:none}}
.upper{{padding:22px 52px 30px;flex:1;display:flex;flex-direction:column;justify-content:center;gap:26px}}
.top-bar{{display:flex;align-items:center;gap:14px;padding-right:235px;margin-bottom:22px}}
.tag-navy{{background:var(--navy);color:#fff;padding:7px 14px;font:700 18px/1 var(--mono);letter-spacing:.06em}}
.tag-pink{{background:var(--pink);color:var(--navy);border:2.5px solid var(--navy);padding:6px 14px;font:700 18px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase}}
.hero-lockup{{display:flex;align-items:center;gap:26px;padding-bottom:20px;border-bottom:4px dashed var(--navy)}}
.stat-hero{{flex:none;display:flex;flex-direction:column;align-items:flex-start;border-right:5px solid var(--navy);padding-right:26px;max-width:340px}}
.big-num{{font:800 112px/.86 var(--cond);color:var(--navy);text-shadow:6px 6px 0 var(--pink);letter-spacing:-.01em;white-space:nowrap}}
.big-sub{{margin-top:9px;background:var(--navy);color:var(--yel);font:700 14px/1.15 var(--mono);letter-spacing:.06em;padding:5px 10px}}
h1{{font:800 {h_size}px/1.04 var(--cond);color:var(--navy);text-transform:uppercase;min-width:0}}
.clip-wrap{{position:relative;margin-top:8px}}
.tape{{position:absolute;top:-16px;left:40px;width:152px;height:34px;background:var(--pink);border:2.5px solid var(--navy);transform:rotate(-3.5deg);z-index:3}}
.tape-r{{position:absolute;top:-14px;right:46px;width:108px;height:30px;background:var(--blue);border:2.5px solid var(--navy);transform:rotate(3deg);z-index:3;opacity:.95}}
.clip-card{{position:relative;background:var(--paper2);border:4px solid var(--navy);box-shadow:12px 12px 0 var(--navy);padding:18px 20px 22px}}
.photo-box{{height:{img_h}px;border:3px solid var(--navy);overflow:hidden;background:#e6dfd0;position:relative}}
.photo-fallback{{height:380px;background:var(--navy);color:var(--yel);border:3px solid var(--navy);padding:38px 28px;display:flex;justify-content:space-between;align-items:center}}
.photo-fallback b{{font:800 92px/.9 var(--cond);text-shadow:5px 5px 0 var(--pink)}}
.photo-fallback span{{font:700 19px/1.3 var(--mono);color:#fffaf0;text-align:right}}
.clip-meta{{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-top:14px;padding-bottom:11px;border-bottom:2px dashed var(--navy);font:700 15px/1 var(--mono);color:var(--navy2);letter-spacing:.05em}}
.clip-summary{{margin-top:12px;font:500 24px/1.35 var(--sans);color:var(--navy)}}
.bottom-navy{{background:var(--navy);border-top:7px solid var(--pink);padding:24px 52px 28px;color:#fffaf0;display:flex;flex-direction:column;gap:15px;flex:none}}
.nota-row{{display:flex;align-items:flex-start;gap:18px}}
.nota-pill{{background:var(--pink);color:var(--navy);font:700 15px/1 var(--mono);letter-spacing:.08em;padding:8px 13px;white-space:nowrap;transform:rotate(-2deg);margin-top:4px;border:2px solid var(--yel)}}
.nota-txt{{font:600 24px/1.34 var(--sans);color:#fffaf0}}
.foot{{border-top:2px solid rgba(255,232,0,.35);padding-top:13px;display:flex;justify-content:space-between;align-items:center;font:700 18px/1 var(--mono);color:var(--yel)}}
</style></head><body><div class="slide">
  <div class="halftone-top"></div>
  <div class="upper">
    <div>
      <div class="top-bar">
        <div class="knot-ring" style="width:56px;height:56px">{logo}</div>
        <span class="tag-navy">KANDA IA · ED. {esc(edition["edition"])}</span>
        <span class="tag-pink">{esc(story["region_pt"])} · {esc(story["num"])}/{total_stories:02d}</span>
      </div>
      <div class="hero-lockup">
        {stat_block}
        <h1>{esc(title)}</h1>
      </div>
    </div>
    <div class="clip-wrap">
      <div class="tape"></div>
      <div class="tape-r"></div>
      <div class="clip-card">
        {media_html}
        <div class="clip-meta"><span>{src_line}</span><span>{src_tag}</span></div>
        <p class="clip-summary">{esc(summary)}</p>
      </div>
    </div>
  </div>
  <div class="bottom-navy">
    {why_block}
    <div class="foot">
      <span>{foot_handle}</span>
      {_progress_dots_html(slide_idx, total_slides, light=True)}
    </div>
  </div>
</div></body></html>"""


def render_carousel_blueprint_html(
    edition: dict,
    story: dict,
    slide_idx: int,
    total_slides: int,
    font_faces: str,
    channel: str = "ig",
) -> str:
    logo = STATIC_LOGO_SVG.format(size=36)
    foot_handle_html = (
        "<b>kandaia.ao</b> · linkedin.com/company/kandaia"
        if channel == "linkedin"
        else "<b>@kandaia.ao</b> · kandaia.ao/ig"
    )
    title = story["title_pt"]
    h_size = _story_title_size(title, 56, 51, 46)
    summary = compact_summary(story, max_chars=215)
    why_text = compact_why(story, max_chars=150)
    total_stories = len(edition["stories"])
    hero_h = compute_photo_height(story.get("photo_aspect"), 1080, 480, 560, 520)

    if story.get("photo_uri"):
        media_inner = _render_editorial_img(story, contain_wide=True)
    else:
        media_inner = (
            f'<div class="hero-fallback"><b>#{esc(story["num"])}</b>'
            f'<span>{esc(story["source_cap_pt"].upper())}</span></div>'
        )

    why_block = ""
    if why_text:
        why_block = (
            '<div class="nota-ribbon">'
            '<span class="nota-tag">NOTA KANDA</span>'
            f'<p class="nota-txt">{esc(why_text)}</p>'
            "</div>"
        )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
html,body{{background:var(--blue);background-image:none}}
.hero-media{{position:relative;width:1080px;height:{hero_h}px;background:#0c1724;overflow:hidden;flex:none}}
.hero-fallback{{width:100%;height:100%;background:var(--navy);color:var(--yel);padding:80px 52px;display:flex;justify-content:space-between;align-items:center}}
.hero-fallback b{{font:800 120px/.9 var(--cond);text-shadow:6px 6px 0 var(--pink)}}
.hero-fallback span{{font:700 22px/1.3 var(--mono);color:#fffaf0;text-align:right}}
.overlay-tl{{position:absolute;top:26px;left:32px;display:flex;align-items:center;gap:10px;z-index:2;max-width:780px}}
.ov-brand{{display:inline-flex;align-items:center;gap:10px;background:var(--paper2);border:2.5px solid var(--navy);box-shadow:4px 4px 0 var(--navy);padding:6px 14px 6px 8px;font:700 17px/1 var(--mono);color:var(--navy)}}
.ov-reg{{background:var(--pink);color:var(--navy);border:2.5px solid var(--navy);box-shadow:4px 4px 0 var(--navy);padding:11px 14px;font:700 17px/1 var(--mono);letter-spacing:.07em;text-transform:uppercase}}
.ruler-strip{{height:76px;background:var(--navy);border-top:4px solid var(--yel);border-bottom:4px solid var(--navy);padding:14px 52px 28px;display:flex;align-items:center;justify-content:space-between;gap:10px;font:700 17px/1 var(--mono);color:var(--yel);letter-spacing:.06em;flex:none}}
.blueprint{{position:relative;flex:1;min-height:0;background:var(--blue);background-image:radial-gradient(rgba(255,255,255,.26) 1.6px,transparent 1.6px),linear-gradient(to right,rgba(255,255,255,.07) 1px,transparent 1px),linear-gradient(to bottom,rgba(255,255,255,.07) 1px,transparent 1px);background-size:28px 28px,112px 112px,112px 112px;padding:0 52px 30px;display:flex;flex-direction:column;justify-content:space-between}}
.reg-mark{{position:absolute;font:700 20px/1 var(--mono);color:rgba(255,255,255,.65)}}
.sheet{{margin-top:-22px;background:var(--paper2);border:3.5px solid var(--navy);box-shadow:12px 12px 0 var(--pink);padding:28px 36px 30px;display:flex;flex-direction:column;gap:18px;z-index:2}}
.sheet-meta{{display:flex;align-items:center;justify-content:space-between;font:700 16px/1 var(--mono);color:var(--blue-t);letter-spacing:.08em;text-transform:uppercase}}
.sheet-meta .chip-ed{{background:var(--navy);color:var(--yel);padding:5px 12px}}
h1{{font:800 {h_size}px/1.04 var(--cond);color:var(--navy);text-transform:uppercase}}
.summary{{font:500 25px/1.36 var(--sans);color:var(--navy)}}
.nota-ribbon{{background:var(--yel);border:3px solid var(--navy);border-left:12px solid var(--pink);padding:16px 20px;display:flex;flex-direction:column;gap:7px}}
.nota-tag{{display:inline-block;align-self:flex-start;background:var(--navy);color:var(--yel);font:700 15px/1 var(--mono);letter-spacing:.09em;padding:5px 10px}}
.nota-txt{{font:700 23.5px/1.32 var(--sans);color:var(--navy)}}
.bp-foot{{display:flex;justify-content:space-between;align-items:center;font:700 18px/1 var(--mono);color:#fffaf0;padding-top:14px}}
.bp-foot span b{{color:var(--yel)}}
</style></head><body><div class="slide">
  <div class="hero-media">
    {media_inner}
    <div class="overlay-tl">
      <div class="ov-brand">{logo}<span>KANDA IA · ED. {esc(edition["edition"])}</span></div>
      <span class="ov-reg">{esc(story["region_pt"])}</span>
    </div>
  </div>
  <div class="ruler-strip">
    <span>FONTE · {esc(story["source_cap_pt"].upper())}</span>
    <span>#{esc(story["num"])} / {total_stories:02d}</span>
  </div>
  <div class="blueprint">
    <span class="reg-mark" style="bottom:64px;left:18px">+</span>
    <span class="reg-mark" style="bottom:64px;right:18px">+</span>
    <div class="sheet">
      <div class="sheet-meta">
        <span>{esc(edition["date_pt"])}</span>
        <span class="chip-ed">FICHA {esc(story["num"])}</span>
      </div>
      <h1>{esc(title)}</h1>
      <p class="summary">{esc(summary)}</p>
      {why_block}
    </div>
    <div class="bp-foot">
      <span>{foot_handle_html}</span>
      {_progress_dots_html(slide_idx, total_slides, light=True)}
    </div>
  </div>
</div></body></html>"""


def render_carousel_story_html(
    edition: dict,
    story: dict,
    slide_idx: int,
    total_slides: int,
    font_faces: str,
    channel: str = "ig",
) -> str:
    layout = story.get("resolved_layout") or "frontpage"
    if layout == "gazeta":
        return render_carousel_gazeta_html(edition, story, slide_idx, total_slides, font_faces, channel=channel)
    if layout == "cartaz":
        return render_carousel_cartaz_html(edition, story, slide_idx, total_slides, font_faces, channel=channel)
    if layout == "blueprint":
        return render_carousel_blueprint_html(edition, story, slide_idx, total_slides, font_faces, channel=channel)
    return render_carousel_frontpage_html(edition, story, slide_idx, total_slides, font_faces, channel=channel)


def render_carousel_cta_html(edition: dict, font_faces: str, channel: str = "ig") -> str:
    is_li = channel == "linkedin"
    cta_url = "kandaia.ao/newsletter" if is_li else "kandaia.ao/ig"
    cta_url_fs = 46 if is_li else 54
    cta_sub = "LINK NO POST · SEGUE A PÁGINA NO LINKEDIN" if is_li else "LINK NA BIO · @KANDAIA.AO"
    foot_right = "linkedin.com/company/kandaia" if is_li else "kandaia.ao"

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
html,body{{background:var(--navy);background-image:none;color:#fff}}
.slide{{padding:44px 48px 42px;justify-content:space-between;border-top:14px solid var(--yel)}}
.top-row{{display:flex;align-items:center;gap:18px;max-width:780px;flex:none}}
.eyebrow{{background:var(--pink);color:#fff;padding:12px 20px;font:700 22px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.logo-circle{{background:var(--paper);border-radius:50%;padding:12px;border:3px solid var(--yel);box-shadow:5px 5px 0 var(--pink);display:inline-flex;flex:none}}
.main{{display:flex;flex-direction:column;gap:40px;flex:1;justify-content:center}}
h1{{font-family:var(--cond);font-weight:700;font-size:138px;line-height:.98;color:var(--yel);text-transform:uppercase;text-shadow:8px 8px 0 var(--pink)}}
.lead{{font-size:39px;line-height:1.34;color:#eef2ff;max-width:32ch}}
.highlights{{display:flex;gap:16px;flex-wrap:wrap}}
.hl-chip{{background:rgba(255,255,255,.08);color:var(--yel);border:2px solid var(--yel);padding:13px 20px;font:700 22px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase}}
.hl-chip.cream{{color:var(--paper);border-color:var(--paper)}}
.cta-box{{background:var(--yel);color:var(--navy);border:4px solid #fff;box-shadow:10px 10px 0 var(--pink);padding:36px 38px;display:flex;justify-content:space-between;align-items:center}}
.cta-box .url{{font:700 {cta_url_fs}px/1 var(--mono);color:var(--navy)}}
.cta-box .sub{{font:700 24px/1.2 var(--mono);text-transform:uppercase;color:var(--blue-t);margin-top:8px}}
.cta-box .arr{{font:700 66px/1 var(--cond);color:var(--pink)}}
.foot{{display:flex;justify-content:space-between;align-items:center;border-top:2px solid rgba(255,255,255,.25);padding-top:20px;font:700 22px/1 var(--mono);color:var(--yel);flex:none}}
</style></head><body><div class="slide">
<div class="top-row">
  <span class="logo-circle">{STATIC_LOGO_SVG.format(size=78)}</span>
  <span class="eyebrow">AI NEWSLETTER BY KANDA IA · ED. {esc(edition["edition"])}</span>
</div>
<div class="main">
  <h1>RECEBE A PRÓXIMA<br>EDIÇÃO POR EMAIL</h1>
  <p class="lead">Segunda, quarta e sexta: o essencial da IA em Angola, África e no mundo. Grátis e sem rastreadores.</p>
  <div class="highlights">
    <span class="hl-chip">ANGOLA · ÁFRICA · MUNDO</span>
    <span class="hl-chip cream">FONTES ORIGINAIS</span>
    <span class="hl-chip">PT &amp; EN</span>
  </div>
  <div class="cta-box">
    <div>
      <div class="url">{cta_url}</div>
      <div class="sub">{cta_sub}</div>
    </div>
    <div class="arr">→</div>
  </div>
</div>
<div class="foot"><span>#KandaIA · #IAemAngola · #IAparaTodos</span><span>{foot_right}</span></div>
</div></body></html>"""


def _ensure_period(text: str) -> str:
    cleaned = text.strip()
    if cleaned and cleaned[-1] not in ".!?…":
        return cleaned + "."
    return cleaned


def build_caption(edition: dict) -> str:
    custom = (edition.get("ig_caption_pt") or "").strip()
    if custom:
        return custom + "\n"

    stories = edition.get("stories") or []
    regional = [
        s
        for s in stories
        if any(k in s.get("region_pt", "").lower() for k in ("angola", "áfrica", "africa"))
    ]
    world = [s for s in stories if s not in regional]

    hook_override = (edition.get("ig_hook_pt") or "").strip()
    if hook_override:
        hook_line = _ensure_period(hook_override)
        remaining_regional = regional
    elif regional:
        hook_line = _ensure_period(regional[0]["title_pt"])
        remaining_regional = regional[1:]
    elif stories:
        hook_line = _ensure_period(stories[0]["title_pt"])
        remaining_regional = []
    else:
        hook_line = ""
        remaining_regional = []

    if regional:
        featured_world = world[:3]
        remaining_count = len(world) - len(featured_world)
    else:
        rest = [s for s in stories if s.get("title_pt") != hook_line.rstrip(".")]
        featured_world = rest[:3]
        remaining_count = len(rest) - len(featured_world)

    blocks: list[str] = []
    if hook_line:
        blocks.append(hook_line)

    for reg_story in remaining_regional:
        blocks.append(_ensure_period(reg_story["title_pt"]))

    if featured_world:
        world_lines = ["No mundo, o destaque desta edição:"]
        for s in featured_world:
            world_lines.append(f"• {s['title_pt'].strip()}")
        blocks.append("\n".join(world_lines))

    also_override = (edition.get("ig_also_pt") or "").strip().rstrip(".")
    if also_override:
        blocks.append(f"E ainda: {also_override}. Desliza até ao fim.")
    elif remaining_count > 0:
        noun = "história" if remaining_count == 1 else "histórias"
        blocks.append(f"E mais {remaining_count} {noun} no carrossel — desliza até ao fim.")

    blocks.append("Qual destas histórias tem mais impacto para ti? Diz nos comentários.")
    blocks.append(
        f"AI Newsletter by Kanda IA · Edição {edition['edition']}\n"
        "Lê a edição completa com fontes originais e subscreve grátis no link da bio: kandaia.ao/ig"
    )
    blocks.append("#KandaIA #IAemAngola #IAparaTodos")
    return "\n\n".join(blocks) + "\n"


def build_preview_html(
    edition: dict,
    carousel_files: list[str],
    story_files: list[str],
    caption: str,
    layout_labels: list[str] | None = None,
) -> str:
    total_car = len(carousel_files)
    labels = layout_labels or []
    car_items = []
    for idx, name in enumerate(carousel_files, 1):
        is_cover = idx == 1
        is_cta = idx == total_car
        cls = "frame frame-car frame-cover" if is_cover else "frame frame-car"
        overlay = (
            f'<div class="ig-guide ig-car-pill">{idx}/{total_car}</div>'
            + (
                '<div class="ig-guide ig-reshare-badge" aria-hidden="true">'
                '<span class="ig-reshare-ico"></span>'
                "</div>"
                if is_cover
                else ""
            )
        )
        if is_cover:
            tag = " · CAPA"
        elif is_cta:
            tag = " · CTA"
        elif 0 <= idx - 2 < len(labels) and labels[idx - 2]:
            tag = f" · {labels[idx - 2].upper()}"
        else:
            tag = ""
        car_items.append(
            f'<figure><div class="{cls}"><img src="carousel/{esc(name)}" alt="{esc(name)}">{overlay}</div>'
            f"<figcaption>{esc(name)}{esc(tag)}</figcaption></figure>"
        )
    car_imgs = "".join(car_items)

    sto_items = []
    for idx, name in enumerate(story_files):
        tag = f" · {labels[idx].upper()}" if idx < len(labels) and labels[idx] else ""
        sto_items.append(
            f'<figure><div class="frame frame-story"><img src="stories/{esc(name)}" alt="{esc(name)}">'
            '<div class="ig-guide ig-story-top"><span>@kandaia.ao · 1m</span></div>'
            '<div class="ig-guide ig-story-bot"><span>Send message</span></div>'
            f"</div><figcaption>{esc(name)}{esc(tag)}</figcaption></figure>"
        )
    sto_imgs = "".join(sto_items)

    fold_at = 120
    hook_preview = caption[:fold_at]
    hook_rest = caption[fold_at:]
    char_count = len(caption.strip())

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8"><meta name="robots" content="noindex"><title>IG Pack · Edição {esc(edition["edition"])}</title>
<style>
body{{font-family:system-ui,sans-serif;background:#f4eedf;color:#12204a;margin:0;padding:24px;line-height:1.45}}
header{{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;margin-bottom:20px;padding-bottom:14px;border-bottom:3px solid #12204a}}
h1,h2{{margin:0 0 10px}}
.toggle-bar{{display:inline-flex;align-items:center;gap:10px;background:#ffe800;border:2px solid #12204a;box-shadow:4px 4px 0 #ff48b0;padding:10px 14px;font:700 13px/1.2 monospace;cursor:pointer;user-select:none}}
.toggle-bar input{{width:16px;height:16px;cursor:pointer;accent-color:#12204a}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px;margin:16px 0 36px}}
.grid-stories{{grid-template-columns:repeat(auto-fill,minmax(220px,1fr))}}
figure{{margin:0;background:#fffaf0;border:2px solid #12204a;padding:8px}}
.frame{{position:relative;overflow:hidden;background:#12204a}}
.frame-car{{aspect-ratio:1080/1350}}
.frame-story{{aspect-ratio:1080/1920}}
img{{display:block;width:100%;height:100%;object-fit:cover}}
figcaption{{font:600 12px/1.4 monospace;margin-top:6px}}
.ig-guide{{display:none;position:absolute;pointer-events:none;box-sizing:border-box}}
body.show-guides .ig-guide{{display:flex}}
body.show-guides .frame-cover{{border-radius:14px;box-shadow:0 0 0 3px rgba(255,72,176,.75) inset}}
.ig-car-pill{{top:3.3%;right:3.3%;padding:4px 9px;border-radius:999px;background:rgba(18,18,18,.78);color:#fff;font:700 11px/1 system-ui,sans-serif;align-items:center;justify-content:center;box-shadow:0 0 0 2px rgba(255,72,176,.65)}}
body.show-guides .frame-car::after{{content:"";position:absolute;top:0;right:0;width:20.4%;height:10.7%;border-left:2px dashed rgba(255,72,176,.85);border-bottom:2px dashed rgba(255,72,176,.85);background:rgba(255,72,176,.14);pointer-events:none}}
.ig-reshare-badge{{top:2.8%;right:2.8%;width:12%;aspect-ratio:1/1;border-radius:22%;background:rgba(255,255,255,.92);border:2px solid rgba(255,72,176,.9);align-items:center;justify-content:center}}
.ig-reshare-ico{{width:48%;height:48%;border:2px solid #12204a;border-radius:2px;box-shadow:3px -3px 0 -1px rgba(255,255,255,.92),3px -3px 0 0 #12204a}}
.ig-story-top{{top:0;left:0;right:0;height:7.8%;background:rgba(255,72,176,.22);border-bottom:2px dashed rgba(255,72,176,.95);color:#fff;font:700 11px/1 system-ui,sans-serif;align-items:center;padding:0 10px}}
.ig-story-bot{{bottom:0;left:0;right:0;height:9.1%;background:rgba(255,72,176,.22);border-top:2px dashed rgba(255,72,176,.95);color:rgba(255,255,255,.95);font:600 11px/1 system-ui,sans-serif;align-items:center;padding:0 10px}}
.cap-panel{{max-width:780px;display:flex;flex-direction:column;gap:14px}}
.cap-meta{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;font:700 13px/1.2 monospace}}
.cap-btn{{background:#0078bf;color:#fff;border:2px solid #12204a;box-shadow:3px 3px 0 #ffe800;padding:8px 14px;font:700 13px/1 monospace;cursor:pointer}}
.fold-box{{background:#fffaf0;border:2px solid #12204a;padding:14px 16px;font:14px/1.5 system-ui,sans-serif;white-space:pre-wrap}}
.fold-cut{{display:inline-block;background:#ff48b0;color:#fff;font:700 11px/1 monospace;padding:2px 6px;margin:0 4px;vertical-align:middle}}
.fold-rest{{opacity:.58}}
pre{{margin:0;background:#12204a;color:#ffe800;padding:18px;white-space:pre-wrap;font:14px/1.5 monospace;border:2px solid #12204a}}
</style></head><body>
<header>
  <div>
    <h1>Kanda IA · Instagram Pack · Edição {esc(edition["edition"])} ({esc(edition["date_pt"])})</h1>
    <div style="font:600 13px/1.3 monospace;color:#33406a">Pré-visualização noindex · Carrossel 1080×1350 + Stories 1080×1920</div>
  </div>
  <label class="toggle-bar"><input type="checkbox" id="guideToggle"><span>Simular sobreposições do Instagram (5/12, badge de partilha, barras de Story)</span></label>
</header>
<h2>Carrossel ({len(carousel_files)} slides · 1080×1350)</h2>
<div class="grid">{car_imgs}</div>
<h2>Stories ({len(story_files)} slides · 1080×1920)</h2>
<div class="grid grid-stories">{sto_imgs}</div>
<h2>Legenda (caption.txt)</h2>
<div class="cap-panel">
  <div class="cap-meta">
    <span>{char_count} caracteres</span>
    <span style="color:#005b93">Corte aproximado &laquo;…mais&raquo;: {fold_at} caracteres</span>
    <button type="button" class="cap-btn" id="copyBtn">Copiar legenda</button>
  </div>
  <div class="fold-box" aria-label="Pré-visualização do corte no feed">{esc(hook_preview)}<span class="fold-cut">…mais (~{fold_at})</span><span class="fold-rest">{esc(hook_rest)}</span></div>
  <pre id="captionText">{esc(caption)}</pre>
</div>
<script>
const toggle = document.getElementById('guideToggle');
toggle.addEventListener('change', () => document.body.classList.toggle('show-guides', toggle.checked));
const copyBtn = document.getElementById('copyBtn');
copyBtn.addEventListener('click', async () => {{
  const text = document.getElementById('captionText').textContent;
  try {{
    await navigator.clipboard.writeText(text);
    copyBtn.textContent = 'Copiado!';
    setTimeout(() => copyBtn.textContent = 'Copiar legenda', 1600);
  }} catch {{
    copyBtn.textContent = 'Seleciona manualmente';
  }}
}});
</script>
</body></html>"""


def _compact_if_overflow(page, target_h: int) -> int:
    """Step text and photo height down slightly (up to 3 passes) only if a slide overflows."""
    sh = page.evaluate("document.documentElement.scrollHeight")
    if sh <= target_h + 2:
        return sh
    step_js = """(targetH) => {
      const h1 = document.querySelector('h1');
      const brief = document.querySelector('.brief, .summary, .clip-summary');
      const whyTxt = document.querySelector('.why-txt, .nota-txt');
      const img = document.querySelector('.car-img, .hero-img, .lead-img, .photo-box, .photo-frame, .hero-media');
      const shrinkFont = (el, factor) => {
        if (!el) return;
        const px = parseFloat(getComputedStyle(el).fontSize);
        if (px > 16) el.style.fontSize = (px * factor).toFixed(1) + 'px';
      };
      for (let i = 0; i < 4; i++) {
        if (document.documentElement.scrollHeight <= targetH + 2) break;
        shrinkFont(h1, 0.94);
        shrinkFont(brief, 0.94);
        shrinkFont(whyTxt, 0.94);
        if (img) {
          const curH = parseFloat(getComputedStyle(img).height);
          if (curH > 260) img.style.height = Math.round(curH * 0.93) + 'px';
        }
      }
      return document.documentElement.scrollHeight;
    }"""
    return page.evaluate(step_js, target_h)


def render_pack(
    edition: dict,
    out_dir: Path,
    no_render: bool = False,
    refresh_media: bool = False,
    no_fetch: bool = False,
) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    car_dir = out_dir / "carousel"
    sto_dir = out_dir / "stories"
    media_dir = out_dir / "media"
    car_dir.mkdir(parents=True, exist_ok=True)
    sto_dir.mkdir(parents=True, exist_ok=True)

    fetch_story_images(edition, media_dir, refresh=refresh_media, no_fetch=no_fetch)
    resolved_count = sum(1 for s in edition["stories"] if s.get("photo_uri"))
    print(f"Story images resolved: {resolved_count}/{len(edition['stories'])}")

    stories = edition["stories"]
    layout_labels = assign_story_layouts(stories)
    print("Layouts assigned:")
    for s in stories:
        stats_dbg = s.get("resolved_stats") or []
        print(f"  #{s['num']} -> {s['resolved_layout']} stats={stats_dbg}")

    font_faces = extract_font_faces()
    total_slides = len(stories) + 2

    carousel_jobs: list[tuple[str, str]] = [
        ("slide-01-cover.png", render_carousel_cover_html(edition, font_faces))
    ]
    for idx, story in enumerate(stories, 1):
        fname = f"slide-{idx + 1:02d}-story-{idx:02d}.png"
        carousel_jobs.append(
            (fname, render_carousel_story_html(edition, story, idx + 1, total_slides, font_faces))
        )
    carousel_jobs.append(
        (f"slide-{total_slides:02d}-cta.png", render_carousel_cta_html(edition, font_faces))
    )

    story_jobs: list[tuple[str, str]] = [
        (f"story-{idx:02d}.png", render_story_html(edition, story, len(stories), font_faces))
        for idx, story in enumerate(stories, 1)
    ]

    caption = build_caption(edition)
    (out_dir / "caption.txt").write_text(caption, encoding="utf-8")
    preview_html = build_preview_html(
        edition,
        [name for name, _ in carousel_jobs],
        [name for name, _ in story_jobs],
        caption,
        layout_labels=layout_labels,
    )
    (out_dir / "preview.html").write_text(preview_html, encoding="utf-8")
    (out_dir / "index.html").write_text(preview_html, encoding="utf-8")

    if no_render:
        print(f"Dry pack (no-render) written to {out_dir}")
        return 0

    from playwright.sync_api import sync_playwright

    overflows: list[str] = []
    broken_imgs: list[str] = []
    img_check_js = "Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).length"

    with sync_playwright() as p:
        browser = p.chromium.launch()
        car_page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for name, doc in carousel_jobs:
            car_page.set_content(doc, wait_until="load")
            sh = _compact_if_overflow(car_page, 1350)
            if sh > 1352:
                overflows.append(f"carousel/{name}: scrollHeight={sh} > 1350")
            bad = car_page.evaluate(img_check_js)
            if bad:
                broken_imgs.append(f"carousel/{name}: {bad} broken image(s)")
            car_page.screenshot(path=str(car_dir / name))

        sto_page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for name, doc in story_jobs:
            sto_page.set_content(doc, wait_until="load")
            sh = _compact_if_overflow(sto_page, 1920)
            if sh > 1922:
                overflows.append(f"stories/{name}: scrollHeight={sh} > 1920")
            bad = sto_page.evaluate(img_check_js)
            if bad:
                broken_imgs.append(f"stories/{name}: {bad} broken image(s)")
            sto_page.screenshot(path=str(sto_dir / name))
        browser.close()

    print(f"Generated {len(carousel_jobs)} carousel slides + {len(story_jobs)} stories in {out_dir}")
    if overflows:
        print("OVERFLOW WARNINGS:")
        for w in overflows:
            print(" ", w)
    else:
        print("Overflow check: 0 overflows")

    if broken_imgs:
        print("BROKEN IMAGE ERRORS:")
        for b in broken_imgs:
            print(" ", b)
        return 1
    print("Image render check: 0 broken images")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Kanda IA Instagram Stories + Carousel pack.")
    parser.add_argument("source", type=Path, help="Path to edition.json or built newsletter/YYYY-MM-DD/index.html")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for the IG pack")
    parser.add_argument("--no-render", action="store_true", help="Write caption.txt and preview.html without rendering PNGs")
    parser.add_argument("--refresh-media", action="store_true", help="Re-download cached story images")
    parser.add_argument("--no-fetch", action="store_true", help="Skip network image fetching (use local/cache only)")
    args = parser.parse_args()

    src = args.source.resolve()
    if src.suffix.lower() == ".json":
        edition = load_from_json(src)
    else:
        edition = load_from_html(src)

    return render_pack(
        edition,
        args.out.resolve(),
        no_render=args.no_render,
        refresh_media=args.refresh_media,
        no_fetch=args.no_fetch,
    )


if __name__ == "__main__":
    raise SystemExit(main())
