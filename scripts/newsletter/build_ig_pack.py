#!/usr/bin/env python3
"""Generate a Riso Mainframe Instagram pack (10 Stories + 12-slide Carousel + caption) from an edition JSON or HTML."""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SITE_CSS = REPO_ROOT / "assets" / "site.css"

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


def encode_image_file(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def resolve_local_image(rel_or_abs: str | None, base_dir: Path) -> str | None:
    if not rel_or_abs:
        return None
    candidate = Path(rel_or_abs)
    if not candidate.is_absolute():
        if (base_dir / candidate).is_file():
            candidate = base_dir / candidate
        elif (REPO_ROOT / candidate).is_file():
            candidate = REPO_ROOT / candidate
    if not candidate.is_file():
        return None
    return encode_image_file(candidate)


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
        stories.append(
            {
                "num": str(s.get("num") or f"{idx:02d}"),
                "tape": s.get("tape") or ("b", "y", "p")[(idx - 1) % 3],
                "region_pt": s.get("region_pt", "Mundo"),
                "title_pt": s["title_pt"],
                "source_cap_pt": f"{s['source_name']} · {s.get('source_date_pt', '')}".strip(" ·"),
                "source_name": s["source_name"],
                "url": s.get("url", ""),
                "photo_uri": resolve_local_image(s.get("photo_path"), json_dir),
                "brief_pt": s["brief_pt"],
                "why_lines": why_lines,
                "ig_summary_pt": s.get("ig_summary_pt", ""),
                "ig_why_pt": s.get("ig_why_pt", ""),
                "ig_stat_pt": s.get("ig_stat_pt", ""),
            }
        )
    return {
        "edition": str(data["edition"]),
        "date": data["date"],
        "date_pt": data["date_pt"],
        "window_pt": data.get("window_pt", data["date_pt"]),
        "tldr_pt": data.get("tldr_pt", ""),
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
    cards = re.findall(r'<article class="card">.*?</article>', top10_m.group(0), re.S)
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
                "brief_pt": brief_pt,
                "why_lines": why_lines,
                "ig_summary_pt": "",
                "ig_why_pt": "",
                "ig_stat_pt": "",
            }
        )

    return {
        "edition": edition,
        "date": date,
        "date_pt": date_pt,
        "window_pt": window_pt,
        "stories": stories,
    }


def compact_summary(story: dict, max_chars: int = 260) -> str:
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
    if len(out) > max_chars + 40:
        out = out[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return out


def compact_why(story: dict, max_chars: int = 165) -> str:
    """Return a single crisp 'Porque importa' takeaway line."""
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


def extract_stat_highlight(story: dict) -> tuple[str, str]:
    """Extract a crisp PT-AO stat or key editorial pull-line for the Riso poster panel."""
    custom = story.get("ig_stat_pt", "").strip()
    if custom:
        return custom, ""

    combined = f"{story['title_pt']}. {story['brief_pt']}"
    patterns = [
        r"\b(\d+(?:[.,]\d+)?\s*%)\b",
        r"\b(\d+(?:[.,]\d+)?\s*(?:segundos?|minutos?|horas?|dias?|meses?|anos?))\b",
        r"\b(\d+(?:[.,]\d+)?\s*(?:embaixadas|consulados|arquivos|agentes|empresas|páginas|chips|tokens|mil|milhões|biliões))\b",
        r"\b((?:19|20)\d{2})\b",
    ]
    for pat in patterns:
        m = re.search(pat, combined, flags=re.I)
        if m:
            stat = m.group(1)
            if len(stat) > 16:
                stat = stat.split()[0]
            # Grab the sentence containing the stat for context
            sents = re.split(r"(?<=[.!?])\s+", combined)
            ctx = ""
            for s in sents:
                if m.group(1) in s:
                    ctx = s.strip()
                    break
            if len(ctx) > 95:
                ctx = ctx[:95].rsplit(" ", 1)[0].rstrip(",;:") + "…"
            return stat.upper(), ctx

    lines = story.get("why_lines") or []
    pull = lines[0] if lines else story["title_pt"]
    if len(pull) > 95:
        pull = pull[:95].rsplit(" ", 1)[0].rstrip(",;:") + "…"
    return "", pull


def story_accent(story: dict) -> str:
    reg = story["region_pt"].lower()
    if "angola" in reg:
        return "#0078bf"
    if "áfrica" in reg or "africa" in reg:
        return "#ff48b0"
    if story.get("tape") == "p":
        return "#ff48b0"
    return "#0078bf"


def base_styles(font_faces: str, width: int, height: int) -> str:
    return f"""<style>
{font_faces}
:root{{--paper:#f4eedf;--paper2:#fffaf0;--navy:#12204a;--navy2:#33406a;--blue:#0078bf;--blue-t:#005b93;--yel:#ffe800;--pink:#ff48b0;--sans:'Kanda Sans',system-ui,sans-serif;--mono:'Kanda Mono',ui-monospace,monospace;--cond:'Kanda Cond','Arial Narrow',Impact,sans-serif}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{width}px;height:{height}px;overflow:hidden;background:var(--paper);background-image:{GRAIN_BG};color:var(--navy);font-family:var(--sans)}}
.slide{{position:relative;width:{width}px;height:{height}px;display:flex;flex-direction:column;overflow:hidden}}
.chip{{display:inline-block;background:var(--yel);color:var(--navy);padding:8px 16px;font:700 22px/1 var(--mono);letter-spacing:.06em;text-transform:uppercase;transform:rotate(-1deg);border:2px solid var(--navy);box-shadow:4px 4px 0 var(--pink)}}
.reg-pill{{display:inline-block;background:var(--navy);color:var(--yel);padding:8px 14px;font:700 20px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.num-badge{{display:inline-block;background:var(--yel);color:var(--navy);border:2px solid var(--navy);padding:7px 14px;font:700 22px/1 var(--mono);letter-spacing:.05em}}
.why-box{{background:var(--paper2);border:2px solid var(--navy);padding:22px 24px}}
.why-lbl{{font:700 17px/1.1 var(--mono);letter-spacing:.08em;text-transform:uppercase;margin-bottom:8px}}
.why-txt{{font:600 24px/1.36 var(--sans);color:var(--navy)}}
</style>"""


def render_story_html(edition: dict, story: dict, total: int, font_faces: str) -> str:
    acc = story_accent(story)
    title = story["title_pt"]
    h_size = 60 if len(title) > 60 else 68
    summary = compact_summary(story, max_chars=260)
    why_text = compact_why(story, max_chars=165)
    stat_big, stat_ctx = extract_stat_highlight(story)

    if story.get("photo_uri"):
        media_html = (
            f'<div class="hero-photo" style="box-shadow:10px 10px 0 {acc}">'
            f'<div class="hero-img"><img src="{story["photo_uri"]}" alt=""></div>'
            f'<div class="photo-cap"><span>FOTO · {esc(story["source_cap_pt"])}</span><b>#{esc(story["num"])}</b></div>'
            f"</div>"
        )
    else:
        stat_html = f'<div class="tb-stat">{esc(stat_big)}</div>' if stat_big else ""
        ctx_html = f'<p class="tb-ctx">{esc(stat_ctx)}</p>' if stat_ctx else ""
        media_html = (
            f'<div class="typo-banner" style="box-shadow:10px 10px 0 {acc}">'
            f'<div class="tb-left"><div class="tb-num">{esc(story["num"])}</div></div>'
            f'<div class="tb-right">'
            f'<div class="tb-reg">{esc(story["region_pt"])}</div>'
            f'{stat_html}{ctx_html}'
            f'<div class="tb-src">FONTE · {esc(story["source_cap_pt"])}</div>'
            f"</div></div>"
        )

    why_block = ""
    if why_text:
        why_block = (
            f'<div class="why-box" style="border-left:10px solid {acc};box-shadow:6px 6px 0 {acc}">'
            f'<div class="why-lbl" style="color:{acc}">PORQUE IMPORTA</div>'
            f'<div class="why-txt" style="font-size:27px;line-height:1.36">{esc(why_text)}</div>'
            f"</div>"
        )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1920)}
<style>
.slide{{padding:165px 60px 185px;justify-content:space-between}}
.top-row{{display:flex;align-items:center;justify-content:space-between;gap:16px}}
.top-left{{display:flex;flex-wrap:wrap;align-items:center;gap:12px}}
.story-main{{display:flex;flex-direction:column;gap:28px;flex:1;justify-content:center;padding:12px 0}}
h1{{font-family:var(--cond);font-weight:700;font-size:{h_size}px;line-height:.98;color:var(--blue-t);text-shadow:4px 3px 0 rgba(255,232,0,.95)}}
.hero-photo{{border:3px solid var(--navy);background:#12204a}}
.hero-img{{height:540px;overflow:hidden;background:#12204a}}
.hero-img img{{display:block;width:100%;height:100%;object-fit:cover;object-position:center 20%}}
.photo-cap{{background:var(--navy);color:#fff;padding:12px 18px;font:600 19px/1.2 var(--mono);display:flex;justify-content:space-between;align-items:center}}
.photo-cap b{{color:var(--yel)}}
.typo-banner{{background:var(--navy);color:#fff;border:3px solid var(--navy);padding:34px 32px;display:grid;grid-template-columns:190px 1fr;gap:26px;align-items:center;background-image:radial-gradient(rgba(255,232,0,.14) 1.2px,transparent 1.2px);background-size:14px 14px}}
.tb-num{{font:700 140px/.82 var(--cond);color:var(--yel);text-shadow:6px 6px 0 var(--pink);text-align:center}}
.tb-right{{display:flex;flex-direction:column;gap:12px;border-left:2px solid rgba(255,255,255,.22);padding-left:24px}}
.tb-reg{{font:700 20px/1 var(--mono);color:var(--pink);text-transform:uppercase;letter-spacing:.08em}}
.tb-stat{{display:inline-block;align-self:flex-start;background:var(--yel);color:var(--navy);padding:6px 14px;font:700 38px/1 var(--cond);letter-spacing:.02em}}
.tb-ctx{{font:600 23px/1.32 var(--sans);color:#eef2ff}}
.tb-src{{font:600 18px/1.2 var(--mono);color:var(--yel);margin-top:4px}}
.brief{{font-size:32px;line-height:1.42;color:var(--navy);font-weight:500}}
.foot{{display:flex;justify-content:space-between;align-items:center;border-top:3px solid var(--navy);padding-top:18px;font:700 21px/1 var(--mono);color:var(--navy)}}
.foot b{{background:var(--yel);padding:4px 8px;border:2px solid var(--navy)}}
</style></head><body><div class="slide">
<div class="top-row">
  <div class="top-left">
    <span class="chip">ED. {esc(edition["edition"])} · {esc(edition["date_pt"])}</span>
    <span class="reg-pill">{esc(story["region_pt"])}</span>
    <span class="num-badge">{esc(story["num"])} / {total:02d}</span>
  </div>
  <div>{STATIC_LOGO_SVG.format(size=84)}</div>
</div>
<div class="story-main">
  <h1>{esc(title)}</h1>
  {media_html}
  <p class="brief">{esc(summary)}</p>
  {why_block}
</div>
<div class="foot"><span>kandaia.ao/ig · @kandaia.ao</span><b>#KandaIA</b></div>
</div></body></html>"""


def render_carousel_cover_html(edition: dict, font_faces: str) -> str:
    stories = edition["stories"]
    teasers = stories[:3]
    teaser_html = "".join(
        f'<div class="t-item"><span class="t-num">{esc(s["num"])}</span>'
        f'<div><span class="t-reg">{esc(s["region_pt"])}</span>'
        f'<p class="t-title">{esc(s["title_pt"])}</p></div></div>'
        for s in teasers
    )
    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
.slide{{padding:64px 68px 58px;justify-content:space-between}}
.top-row{{display:flex;justify-content:space-between;align-items:flex-start}}
.eyebrow{{display:inline-block;background:var(--navy);color:var(--yel);padding:10px 18px;font:700 22px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.hero{{margin:8px 0}}
.hero h1{{font-family:var(--cond);font-weight:700;font-size:138px;line-height:.9;color:var(--blue-t);text-transform:uppercase;text-shadow:8px 6px 0 var(--yel)}}
.hero .sub{{margin-top:18px;display:inline-block;background:var(--yel);border:3px solid var(--navy);box-shadow:6px 6px 0 var(--pink);padding:10px 20px;font:700 28px/1.1 var(--mono);text-transform:uppercase}}
.teasers{{background:var(--paper2);border:3px solid var(--navy);box-shadow:10px 10px 0 var(--blue),-5px -5px 0 var(--yel);padding:26px 28px;display:flex;flex-direction:column;gap:20px}}
.t-item{{display:grid;grid-template-columns:56px 1fr;gap:16px;align-items:start;padding-bottom:16px;border-bottom:2px dashed rgba(18,32,74,.25)}}
.t-item:last-child{{padding-bottom:0;border-bottom:0}}
.t-num{{background:var(--navy);color:var(--yel);font:700 30px/1 var(--cond);text-align:center;padding:8px 0;border:2px solid var(--navy)}}
.t-reg{{display:inline-block;font:700 17px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase;color:var(--pink);margin-bottom:4px}}
.t-title{{font:700 29px/1.14 var(--cond);color:var(--navy)}}
.cta-row{{display:flex;justify-content:space-between;align-items:center}}
.swipe{{background:var(--yel);color:var(--navy);border:3px solid var(--navy);box-shadow:6px 6px 0 var(--pink);padding:14px 24px;font:700 25px/1 var(--mono);text-transform:uppercase}}
.handle{{font:700 24px/1 var(--mono);color:var(--navy)}}
</style></head><body><div class="slide">
<div class="top-row">
  <span class="eyebrow">AI NEWSLETTER BY KANDA IA · ED. {esc(edition["edition"])}</span>
  <div>{STATIC_LOGO_SVG.format(size=104)}</div>
</div>
<div class="hero">
  <h1>TOP 10<br>DE IA</h1>
  <div class="sub">{esc(edition["date_pt"])} · ANGOLA, ÁFRICA E MUNDO</div>
</div>
<div class="teasers">{teaser_html}</div>
<div class="cta-row">
  <span class="swipe">DESLIZA PARA VER AS 10 →</span>
  <span class="handle">@kandaia.ao</span>
</div>
</div></body></html>"""


def render_carousel_story_html(edition: dict, story: dict, slide_idx: int, total_slides: int, font_faces: str) -> str:
    acc = story_accent(story)
    title = story["title_pt"]
    h_size = 50 if len(title) > 60 else 58
    summary = compact_summary(story, max_chars=260)
    why_text = compact_why(story, max_chars=165)
    stat_big, stat_ctx = extract_stat_highlight(story)

    if story.get("photo_uri"):
        left_col = (
            f'<div class="photo-col" style="box-shadow:9px 9px 0 {acc}">'
            f'<div class="photo-frame"><img src="{story["photo_uri"]}" alt=""></div>'
            f'<div class="photo-bar"><span>FOTO · {esc(story["source_name"])}</span><b>ED. {esc(edition["edition"])}</b></div>'
            f"</div>"
        )
    else:
        stat_block = f'<div class="tc-stat">{esc(stat_big)}</div>' if stat_big else ""
        ctx_block = f'<p class="tc-ctx">{esc(stat_ctx)}</p>' if stat_ctx else ""
        left_col = (
            f'<div class="typo-col" style="box-shadow:9px 9px 0 {acc}">'
            f'<div class="tc-top">{esc(story["region_pt"])} · ED. {esc(edition["edition"])}</div>'
            f'<div class="tc-mid">'
            f'<div class="tc-num">{esc(story["num"])}</div>'
            f'{stat_block}{ctx_block}'
            f'</div>'
            f'<div class="tc-foot"><span>FONTE</span><strong>{esc(story["source_cap_pt"])}</strong></div>'
            f"</div>"
        )

    why_block = ""
    if why_text:
        why_block = (
            f'<div class="why-box" style="border-left:9px solid {acc};box-shadow:6px 6px 0 {acc}">'
            f'<div class="why-lbl" style="color:{acc}">PORQUE IMPORTA</div>'
            f'<div class="why-txt">{esc(why_text)}</div>'
            f"</div>"
        )

    dots = "".join(
        f'<span class="dot{" on" if i == slide_idx else ""}"></span>'
        for i in range(1, total_slides + 1)
    )

    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
.slide{{padding:48px 56px 46px;justify-content:space-between;gap:22px}}
.top-row{{display:flex;justify-content:space-between;align-items:center}}
.top-left{{display:flex;align-items:center;gap:12px}}
h1{{font-family:var(--cond);font-weight:700;font-size:{h_size}px;line-height:.99;color:var(--blue-t);text-shadow:4px 3px 0 rgba(255,232,0,.95)}}
.split{{display:grid;grid-template-columns:390px 1fr;gap:34px;align-items:stretch;flex:1;min-height:0}}
.photo-col{{display:flex;flex-direction:column;border:3px solid var(--navy);background:#12204a;min-height:0}}
.photo-frame{{flex:1;min-height:0;overflow:hidden}}
.photo-frame img{{display:block;width:100%;height:100%;object-fit:cover;object-position:center 20%}}
.photo-bar{{background:var(--navy);color:#fff;padding:12px 16px;font:600 17px/1.2 var(--mono);display:flex;justify-content:space-between;align-items:center;gap:8px}}
.photo-bar b{{color:var(--yel);flex:none}}
.typo-col{{display:flex;flex-direction:column;justify-content:space-between;border:3px solid var(--navy);background:var(--navy);color:#fff;padding:28px 26px;background-image:radial-gradient(rgba(255,232,0,.14) 1.2px,transparent 1.2px);background-size:14px 14px}}
.tc-top{{font:700 18px/1 var(--mono);color:var(--pink);letter-spacing:.1em;text-transform:uppercase}}
.tc-mid{{display:flex;flex-direction:column;gap:16px}}
.tc-num{{font:700 148px/.84 var(--cond);color:var(--yel);text-shadow:6px 6px 0 var(--pink)}}
.tc-stat{{display:inline-block;align-self:flex-start;background:var(--yel);color:var(--navy);padding:7px 14px;font:700 34px/1 var(--cond);letter-spacing:.02em}}
.tc-ctx{{font:600 22px/1.34 var(--sans);color:#eef2ff}}
.tc-foot{{border-top:2px solid rgba(255,255,255,.25);padding-top:14px;display:flex;flex-direction:column;gap:4px;font-family:var(--mono)}}
.tc-foot span{{font-size:14px;color:var(--yel);letter-spacing:.08em}}
.tc-foot strong{{font-size:18px;color:#fff;line-height:1.25}}
.text-col{{display:flex;flex-direction:column;justify-content:center;gap:28px;min-width:0;padding:4px 0}}
.brief{{font-size:29px;line-height:1.42;color:var(--navy);font-weight:500}}
.foot{{display:flex;justify-content:space-between;align-items:center;border-top:3px solid var(--navy);padding-top:14px}}
.dots{{display:flex;gap:8px;align-items:center}}
.dot{{width:12px;height:12px;border:2px solid var(--navy);background:transparent}}
.dot.on{{background:var(--pink);width:26px}}
.site{{font:700 20px/1 var(--mono);color:var(--navy)}}
</style></head><body><div class="slide">
<div class="top-row">
  <div class="top-left">
    <span class="num-badge">{esc(story["num"])} / {len(edition["stories"]):02d}</span>
    <span class="reg-pill">{esc(story["region_pt"])}</span>
  </div>
  <div>{STATIC_LOGO_SVG.format(size=72)}</div>
</div>
<h1>{esc(title)}</h1>
<div class="split">
  {left_col}
  <div class="text-col">
    <p class="brief">{esc(summary)}</p>
    {why_block}
  </div>
</div>
<div class="foot">
  <div class="dots">{dots}</div>
  <span class="site">kandaia.ao/ig · @kandaia.ao</span>
</div>
</div></body></html>"""


def render_carousel_cta_html(edition: dict, font_faces: str) -> str:
    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8">{base_styles(font_faces, 1080, 1350)}
<style>
html,body{{background:var(--navy);background-image:none;color:#fff}}
.slide{{padding:72px 72px 64px;justify-content:space-between;border-top:14px solid var(--yel)}}
.top-row{{display:flex;justify-content:space-between;align-items:center}}
.eyebrow{{background:var(--pink);color:#fff;padding:10px 18px;font:700 22px/1 var(--mono);letter-spacing:.08em;text-transform:uppercase}}
.logo-circle{{background:var(--paper);border-radius:50%;padding:12px;border:3px solid var(--yel);box-shadow:5px 5px 0 var(--pink);display:inline-flex}}
.main{{display:flex;flex-direction:column;gap:28px}}
h1{{font-family:var(--cond);font-weight:700;font-size:108px;line-height:.94;color:var(--yel);text-transform:uppercase;text-shadow:6px 6px 0 var(--pink)}}
.lead{{font-size:34px;line-height:1.35;color:#eef2ff;max-width:26ch}}
.cta-box{{background:var(--yel);color:var(--navy);border:4px solid #fff;box-shadow:10px 10px 0 var(--pink);padding:28px 32px;display:flex;justify-content:space-between;align-items:center}}
.cta-box .url{{font:700 44px/1 var(--mono);color:var(--navy)}}
.cta-box .sub{{font:700 22px/1.2 var(--mono);text-transform:uppercase;color:var(--blue-t);margin-top:8px}}
.cta-box .arr{{font:700 54px/1 var(--cond);color:var(--pink)}}
.foot{{display:flex;justify-content:space-between;align-items:center;border-top:2px solid rgba(255,255,255,.25);padding-top:20px;font:700 22px/1 var(--mono);color:var(--yel)}}
</style></head><body><div class="slide">
<div class="top-row">
  <span class="eyebrow">AI NEWSLETTER BY KANDA IA · ED. {esc(edition["edition"])}</span>
  <span class="logo-circle">{STATIC_LOGO_SVG.format(size=84)}</span>
</div>
<div class="main">
  <h1>RECEBE O PRÓXIMO<br>TOP 10 POR EMAIL</h1>
  <p class="lead">Segunda, quarta e sexta: o essencial da IA em Angola, África e no mundo. Grátis e sem rastreadores.</p>
  <div class="cta-box">
    <div>
      <div class="url">kandaia.ao/ig</div>
      <div class="sub">LINK NA BIO · @KANDAIA.AO</div>
    </div>
    <div class="arr">→</div>
  </div>
</div>
<div class="foot"><span>#KandaIA · #IAemAngola · #IAparaTodos</span><span>kandaia.ao</span></div>
</div></body></html>"""


def build_caption(edition: dict) -> str:
    lines = [
        f"AI Newsletter by Kanda IA · Edição {edition['edition']} ({edition['date_pt']})",
        "",
        "O Top 10 de IA desta edição — Angola, África e o mundo:",
        "",
    ]
    for s in edition["stories"]:
        lines.append(f"{s['num']}. [{s['region_pt']}] {s['title_pt']}")
    lines.extend(
        [
            "",
            "Lê a edição completa com as fontes originais e subscreve grátis no link da bio:",
            "kandaia.ao/ig",
            "",
            "#KandaIA #IAemAngola #IAparaTodos",
        ]
    )
    return "\n".join(lines) + "\n"


def build_preview_html(edition: dict, carousel_files: list[str], story_files: list[str], caption: str) -> str:
    car_imgs = "".join(
        f'<figure><img src="carousel/{esc(name)}" alt="{esc(name)}"><figcaption>{esc(name)}</figcaption></figure>'
        for name in carousel_files
    )
    sto_imgs = "".join(
        f'<figure><img src="stories/{esc(name)}" alt="{esc(name)}"><figcaption>{esc(name)}</figcaption></figure>'
        for name in story_files
    )
    return f"""<!doctype html><html lang="pt-AO"><head><meta charset="utf-8"><title>IG Pack · Edição {esc(edition["edition"])}</title>
<style>
body{{font-family:system-ui,sans-serif;background:#f4eedf;color:#12204a;margin:0;padding:24px}}
h1,h2{{margin:0 0 12px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px;margin:16px 0 36px}}
figure{{margin:0;background:#fffaf0;border:2px solid #12204a;padding:8px}}
img{{display:block;width:100%;height:auto}}
figcaption{{font:600 12px/1.4 monospace;margin-top:6px}}
pre{{background:#12204a;color:#ffe800;padding:18px;white-space:pre-wrap;font:14px/1.5 monospace;max-width:780px}}
</style></head><body>
<h1>Kanda IA · Instagram Pack · Edição {esc(edition["edition"])} ({esc(edition["date_pt"])})</h1>
<h2>Carrossel (12 slides · 1080×1350)</h2>
<div class="grid">{car_imgs}</div>
<h2>Stories (10 slides · 1080×1920)</h2>
<div class="grid">{sto_imgs}</div>
<h2>Legenda (caption.txt)</h2>
<pre>{esc(caption)}</pre>
</body></html>"""


def render_pack(edition: dict, out_dir: Path, no_render: bool = False) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    car_dir = out_dir / "carousel"
    sto_dir = out_dir / "stories"
    car_dir.mkdir(parents=True, exist_ok=True)
    sto_dir.mkdir(parents=True, exist_ok=True)

    stories = edition["stories"]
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
    (out_dir / "preview.html").write_text(
        build_preview_html(
            edition,
            [name for name, _ in carousel_jobs],
            [name for name, _ in story_jobs],
            caption,
        ),
        encoding="utf-8",
    )

    if no_render:
        print(f"Dry pack (no-render) written to {out_dir}")
        return

    from playwright.sync_api import sync_playwright

    overflows: list[str] = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        car_page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
        for name, doc in carousel_jobs:
            car_page.set_content(doc, wait_until="load")
            sh = car_page.evaluate("document.documentElement.scrollHeight")
            if sh > 1352:
                overflows.append(f"carousel/{name}: scrollHeight={sh} > 1350")
            car_page.screenshot(path=str(car_dir / name))

        sto_page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        for name, doc in story_jobs:
            sto_page.set_content(doc, wait_until="load")
            sh = sto_page.evaluate("document.documentElement.scrollHeight")
            if sh > 1922:
                overflows.append(f"stories/{name}: scrollHeight={sh} > 1920")
            sto_page.screenshot(path=str(sto_dir / name))
        browser.close()

    print(f"Generated {len(carousel_jobs)} carousel slides + {len(story_jobs)} stories in {out_dir}")
    if overflows:
        print("OVERFLOW WARNINGS:")
        for w in overflows:
            print(" ", w)
    else:
        print("Overflow check: 0 overflows")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Kanda IA Instagram Stories + Carousel pack.")
    parser.add_argument("source", type=Path, help="Path to edition.json or built newsletter/YYYY-MM-DD/index.html")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for the IG pack")
    parser.add_argument("--no-render", action="store_true", help="Write caption.txt and preview.html without rendering PNGs")
    args = parser.parse_args()

    src = args.source.resolve()
    if src.suffix.lower() == ".json":
        edition = load_from_json(src)
    else:
        edition = load_from_html(src)

    render_pack(edition, args.out.resolve(), no_render=args.no_render)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
