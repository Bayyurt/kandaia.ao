#!/usr/bin/env python3
"""Build a Riso Mainframe Kanda IA newsletter edition (web PT/EN, email HTML, WhatsApp)."""

from __future__ import annotations

import argparse
import base64
import copy
import html
import json
import re
import shutil
import urllib.parse
from pathlib import Path

import sys
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))
from edition_signup import CAPTURE_SCRIPT, signup_block, top_link  # noqa: E402
from edition_shell import (  # noqa: E402
    SHELL_CSS_TAG,
    SHELL_JS_TAG,
    edition_ambient_html,
    edition_header_html,
    inline_shell_css_tag,
    inline_shell_js_tag,
)

FEED_LINK = '<link rel="alternate" type="application/rss+xml" title="Kanda IA — Newsletter e blog" href="https://kandaia.ao/feed.xml">'

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TEMPLATE = REPO_ROOT / "newsletter" / "2026-12-18" / "index.html"
DEFAULT_STILL = REPO_ROOT / "newsletter" / "2026-12-18" / "kanda-still.png"
LIVE_BASE = "https://kandaia.ao/newsletter"
PREVIEW_BASE = "https://bayyurt.github.io/kanda-preview/nl"


def extract_template_parts(template_path: Path) -> dict[str, str]:
    """Extract shared CSS, SVGs, and inline scripts from an existing Riso edition."""
    text = template_path.read_text(encoding="utf-8")
    text = re.sub(r'<link rel="stylesheet" href="/assets/edition-shell\.css[^"]*">', "", text)
    text = re.sub(r'<style id="kanda-edition-shell-css">.*?</style>', "", text, flags=re.S)
    text = re.sub(r'<script src="/assets/edition-shell\.js[^"]*" defer></script>', "", text)
    text = re.sub(r'<script id="kanda-edition-shell-js">.*?</script>', "", text, flags=re.S)

    style_m = re.search(r"<style>.*?</style>", text, re.S)
    hero_bg_m = re.search(r'(<canvas id="rip".*?)<div class="wrap col">', text, re.S)
    logo_m = re.search(r'(<div id="logo" class="logo3".*?</div>)</section>', text, re.S)
    top10_svg_m = re.search(r'<section id="top10" class="sec"><h2 class="sh">(<svg.*?</svg>)', text, re.S)
    sources_svg_m = re.search(r'<section id="sources" class="sec"><h2 class="sh">(<svg.*?</svg>)', text, re.S)
    scripts_m = re.search(r'(<script>.*?)<script src="/assets/signup\.js\?v=7" defer></script>', text, re.S)

    parts = {
        "style": style_m.group(0) if style_m else "",
        "hero_bg": hero_bg_m.group(1) if hero_bg_m else "",
        "logo": logo_m.group(1) if logo_m else "",
        "top10_svg": top10_svg_m.group(1) if top10_svg_m else "",
        "sources_svg": sources_svg_m.group(1) if sources_svg_m else "",
        "scripts": scripts_m.group(1) if scripts_m else "",
    }
    # The template edition may already carry the inline signup scripts; the builder adds them itself.
    parts["scripts"] = re.sub(r'<script src="/assets/signup-capture\.js\?v=\d+" defer></script>', "", parts["scripts"])
    parts["scripts"] = parts["scripts"].replace(
        "KandaAvatar.init({logo:'#logo',column:'.wrap'})",
        "KandaAvatar.init({logo:'#logo',chips:'header.kanda-site-top',column:'.wrap'})",
    )
    missing = [k for k, v in parts.items() if not v]
    if missing:
        raise RuntimeError(f"Template extraction failed for {template_path}: missing {missing}")
    return parts


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def format_why(value: str | list[str]) -> str:
    if isinstance(value, list):
        return "<br>".join(esc(line) for line in value if str(line).strip())
    return "<br>".join(esc(line) for line in str(value).splitlines() if line.strip())


def resolve_snip_media(story: dict, json_dir: Path) -> tuple[str, int, int] | None:
    snip_path = story.get("snip_path")
    if not snip_path:
        return None
    candidate = Path(snip_path)
    if not candidate.is_absolute():
        if (json_dir / candidate).is_file():
            candidate = json_dir / candidate
        elif (REPO_ROOT / candidate).is_file():
            candidate = REPO_ROOT / candidate
    if not candidate.is_file():
        return None
    raw = candidate.read_bytes()
    ext = candidate.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext or 'png'}"
    w, h = 600, 360
    try:
        import io
        from PIL import Image

        with Image.open(io.BytesIO(raw)) as im:
            w, h = im.size
    except Exception:
        pass
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}", w, h


def render_card(story: dict, idx: int, json_dir: Path) -> str:
    num = esc(story.get("num") or f"{idx:02d}")
    tape = story.get("tape") or ("b", "y", "p")[(idx - 1) % 3]
    url = esc(story["url"])
    src_name = esc(story["source_name"])
    reg_pt = esc(story.get("region_pt", "Mundo"))
    reg_en = esc(story.get("region_en", "World"))
    title_pt = esc(story["title_pt"])
    title_en = esc(story["title_en"])
    date_pt = esc(story.get("source_date_pt", ""))
    date_en = esc(story.get("source_date_en", ""))
    brief_pt = esc(story["brief_pt"])
    brief_en = esc(story["brief_en"])
    why_pt = format_why(story["why_pt"])
    why_en = format_why(story["why_en"])

    snip = resolve_snip_media(story, json_dir)
    shot_html = ""
    if snip:
        snip_uri, img_w, img_h = snip
        shot_html = (
            f'<figure class="shot"><a href="{url}" rel="noopener" target="_blank" '
            f'aria-label="{src_name} article image">'
            f'<img src="{snip_uri}" alt="{src_name} article image" width="{img_w}" height="{img_h}">'
            f"</a></figure>"
        )

    return (
        f'<article id="n{num}" class="card"><span class="tape {esc(tape)}" aria-hidden="true"></span>'
        f'<div class="strip"><span><span lang="pt">{reg_pt}</span><span lang="en">{reg_en}</span></span>'
        f'<span class="sid">p. {num}</span></div>'
        f'<div class="cb"><h3><span class="num">{num}</span>'
        f'<span lang="pt">{title_pt}</span><span lang="en">{title_en}</span></h3>'
        f"{shot_html}"
        f'<a class="cap" href="{url}" rel="noopener" target="_blank">'
        f'<span lang="pt">{src_name} · {date_pt}</span><span lang="en">{src_name} · {date_en}</span></a>'
        f'<p class="brief"><span lang="pt">{brief_pt}</span><span lang="en">{brief_en}</span></p>'
        f'<p class="why"><b><span lang="pt">Nota Kanda:</span><span lang="en">Kanda note:</span></b> '
        f'<span lang="pt">{why_pt}</span><span lang="en">{why_en}</span></p>'
        f'<div class="meta"><span class="who"><span lang="pt">{src_name} · {date_pt}</span>'
        f'<span lang="en">{src_name} · {date_en}</span></span>'
        f'<span class="links"><a href="{url}" rel="noopener" target="_blank">{src_name}</a></span></div>'
        f"</div></article>"
    )



PT_MONTHS = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
EN_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
TLDR_PREFIX = re.compile(
    r"^(Dez histórias dest[ae] (edição|semana)[^.]*?:\s*|Ten stories th(is|at) (edition|week)[^.]*?:\s*"
    r"|A Kanda IA co-liderou.*?\.\s*E as dez histórias desta edição:\s*"
    r"|Kanda IA co-led.*?\.\s*Plus the ten stories this edition:\s*)"
)


def seo_date_label(date: str, lang: str) -> str:
    yyyy, mm, dd = date.split("-")
    months = PT_MONTHS if lang == "pt" else EN_MONTHS
    return f"{int(dd)} {months[int(mm) - 1]} {yyyy}"


def seo_description(summary: str, limit: int = 160) -> str:
    """Edition summary (TL;DR) without its boilerplate intro, cut at whole clauses."""
    text = re.sub(r"\s+", " ", str(summary or "")).strip()
    text = TLDR_PREFIX.sub("", text, count=1).strip()
    if text:
        text = text[0].upper() + text[1:]
    if len(text) <= limit:
        return text
    out = ""
    for part in re.split(r"(?<=[.;])\s+", text):
        cand = (out + " " + part).strip()
        if len(cand) <= limit:
            out = cand
        else:
            break
    if out:
        return out if out.endswith((".", "!", "?")) else out.rstrip(";") + "."
    cut = text[: limit - 1]
    best = -1
    for sep in (". ", "; ", ", "):
        i = cut.rfind(sep)
        if i > 70:
            best = i
            break
    if best < 0:
        return cut[: cut.rfind(" ")].rstrip(" ,;:.") + "…"
    return cut[:best].rstrip(" ,;:") + "."


def seo_meta(data: dict, lang: str, canonical: str, og_image: str) -> dict[str, str]:
    """Lead-story title, summary description and NewsArticle JSON-LD for one edition page."""
    stories = data.get("stories") or []
    lead = str(stories[0]["title_pt" if lang == "pt" else "title_en"]).strip() if stories else ""
    lead = re.sub(r"\s+", " ", lead)
    desc = seo_description(data["tldr_pt" if lang == "pt" else "tldr_en"])
    title = f"{lead} · {seo_date_label(data['date'], lang)} · Kanda IA" if lead else f"AI Newsletter by Kanda IA · {data['title_date']}"
    ld = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": lead or title,
        "description": desc,
        "inLanguage": "pt-PT" if lang == "pt" else "en",
        "datePublished": data["date"],
        "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
        "url": canonical,
        "image": [og_image],
        "author": {"@type": "Organization", "name": "Kanda IA", "url": "https://kandaia.ao/"},
        "publisher": {
            "@type": "Organization",
            "name": "Kanda IA",
            "url": "https://kandaia.ao/",
            "logo": {"@type": "ImageObject", "url": "https://kandaia.ao/assets/og-riso.png"},
        },
        "isPartOf": {
            "@type": "Periodical",
            "name": "AI Newsletter by Kanda IA",
            "url": "https://kandaia.ao/newsletter/",
        },
    }
    return {
        "title": esc(title),
        "description": esc(desc),
        "jsonld": json.dumps(ld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
    }


def render_web_page(data: dict, parts: dict[str, str], json_dir: Path, lang: str, preview: bool) -> str:
    date = data["date"]
    base = PREVIEW_BASE if preview else LIVE_BASE
    pt_url = f"{base}/{date}/"
    en_url = f"{base}/{date}/en/"
    canonical = en_url if lang == "en" else pt_url
    og_image = f"{pt_url}kanda-still.png"

    ed = esc(data["edition"])
    title_date = esc(data["title_date"])
    date_pt = esc(data["date_pt"])
    date_en = esc(data["date_en"])
    win_pt = esc(data["window_pt"])
    win_en = esc(data["window_en"])
    tldr_pt = esc(data["tldr_pt"])
    tldr_en = esc(data["tldr_en"])
    stories = data["stories"]
    count = len(stories)

    note_pt = esc(data.get("note_pt") or f"{count} histórias de {data['window_pt']}, de Angola, de África e do mundo.")
    note_en = esc(data.get("note_en") or f"{count} stories from {data['window_en']}, from Angola, Africa and the world.")

    robots_meta = '<meta name="robots" content="noindex">' if preview else ""
    wx = data.get("weather")
    wx_html = ""
    if wx:
        wx_html = (
            f'<p class="wx-strip" role="status" title="Open-Meteo">'
            f'<span lang="pt">Luanda · {esc(wx["temp_pt"])}°C · {esc(wx["cond_pt"])}</span>'
            f'<span lang="en">Luanda · {esc(wx["temp_en"])}°C · {esc(wx["cond_en"])}</span>'
            f'<span class="wx-src" aria-hidden="true"> · Open-Meteo</span></p>'
        )

    pt_pressed = "false" if lang == "en" else "true"
    en_pressed = "true" if lang == "en" else "false"

    cards_html = "\n".join(render_card(s, i, json_dir) for i, s in enumerate(stories, 1))
    sources_html = "".join(
        f'<li><a href="{esc(s["url"])}" rel="noopener" target="_blank">{esc(s["source_name"])}</a></li>'
        for s in stories
    )

    signup_script = "" if preview else CAPTURE_SCRIPT + '<script src="/assets/signup.js?v=7" defer></script>'
    shell_css = inline_shell_css_tag() if preview else SHELL_CSS_TAG
    shell_js = inline_shell_js_tag() if preview else SHELL_JS_TAG
    style_html = parts["style"]
    if ".ba{" not in style_html:
        style_html = style_html.replace(
            ".bt{color:#fff;text-decoration:none}",
            ".bt{color:#fff;text-decoration:none}.ba{color:#ffe800;text-decoration:none;border-bottom:2px solid transparent;padding:2px 0}.ba:hover,.ba:focus-visible{border-bottom-color:#ffe800}",
        )

    seo = seo_meta(data, lang, canonical, og_image)
    ambient_html = edition_ambient_html(ed)
    header_html = edition_header_html("bi", lang, wx_html)
    return (
        f'<!doctype html><html lang="{lang}" data-lang="{lang}"><head><meta charset="utf-8">\n'
        f"{robots_meta}\n"
        f'<link rel="canonical" href="{canonical}">\n'
        f'<link rel="alternate" hreflang="pt" href="{pt_url}">\n'
        f'<link rel="alternate" hreflang="en" href="{en_url}">\n'
        f'<link rel="alternate" hreflang="x-default" href="{pt_url}">'
        f"{FEED_LINK}"
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{seo['title']}</title>"
        f'<meta name="description" content="{seo['description']}">'
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="{seo['title']}">'
        f'<meta property="og:description" content="{seo['description']}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="{og_image}">'
        f'<script type="application/ld+json">{seo["jsonld"]}</script>'
        f'<meta name="theme-color" content="#0078bf">{style_html}{shell_css}</head>'
        f'<body class="kanda-edition"><a class="skip" href="#main"><span lang="pt">Saltar para o conteúdo</span><span lang="en">Skip to content</span></a>\n'
        f"{ambient_html}\n"
        f"{header_html}"
        f'{top_link("bi")}\n'
        f'<canvas id="ghost" aria-hidden="true"></canvas><main id="main">'
        f'<section class="hero">{parts["hero_bg"]}<div class="wrap col">\n'
        f'<h1>AI Newsletter <span class="by">by Kanda <span class="y">IA</span></span></h1>\n'
        f'<p class="lead"><span lang="pt">IA de Angola, de África e do mundo, com ligações para as fontes originais.</span>'
        f'<span lang="en">AI from Angola, Africa and the world, with links to the original sources.</span></p>'
        f'<p class="issue"><span lang="pt">Edição {ed} · período {win_pt}</span>'
        f'<span lang="en">Edition {ed} · window {win_en}</span></p>\n'
        f'<div class="counts"><span><b>{count}</b> <span lang="pt">histórias</span><span lang="en">stories</span></span>'
        f'<span><b>{count}</b> <span lang="pt">fontes</span><span lang="en">sources</span></span></div>'
        f'</div>{parts["logo"]}</section>\n'
        f'<div class="wrap col"><div class="tldr screen"><p class="h">&gt; read --tldr</p>'
        f'<p><span class="d"><span lang="pt">Em resumo</span><span lang="en">TL;DR</span></span> '
        f'<span lang="pt">{tldr_pt}</span><span lang="en">{tldr_en}</span></p></div>\n'
        f'<nav class="chips" id="navChips" aria-label="Secções"><div class="chipsin">'
        f'<button type="button" class="chip active" data-target="top10"><span lang="pt">Notícias</span><span lang="en">Stories</span></button>'
        f'<button type="button" class="chip" data-target="sources"><span lang="pt">Fontes</span><span lang="en">Sources</span></button>'
        f'</div></nav>\n'
        f'<section id="top10" class="sec"><h2 class="sh">{parts["top10_svg"]}<span><span lang="pt">Notícias</span><span lang="en">Stories</span></span><small>{count}</small></h2>'
        f'<p class="note"><span lang="pt">{note_pt}</span><span lang="en">{note_en}</span></p>'
        f"{cards_html}</section>"
        f'<section id="sources" class="sec"><h2 class="sh">{parts["sources_svg"]}<span><span lang="pt">Fontes</span><span lang="en">Sources</span></span><small>{count}</small></h2>'
        f'<ol class="sources">{sources_html}</ol></section></div></main>\n'
        f'{signup_block(("/newsletter/" + date + "/en/") if lang == "en" else ("/newsletter/" + date + "/"), "bi", preview)}\n'
        f'<footer class="foot"><div class="wrap col">'
        f'<p class="motto"><span lang="pt">Aprender, experimentar e partilhar.</span><span lang="en">Learn, experiment and share.</span></p>'
        f'<p class="small"><a href="/newsletter/">← Arquivo / Archive</a> · AI Newsletter by Kanda IA · '
        f'<span lang="pt">{date_pt}</span><span lang="en">{date_en}</span> · #KandaIA</p>'
        f"</div></footer>\n"
        f'{parts["scripts"]}{signup_script}{shell_js}</body></html>\n'
    )


def _resolve_snip_path(story: dict, json_dir: Path) -> Path | None:
    """Resolve a story's snip_path relative to json_dir or REPO_ROOT."""
    snip_path = story.get("snip_path")
    if not snip_path:
        return None
    candidate = Path(snip_path)
    if not candidate.is_absolute():
        if (json_dir / candidate).is_file():
            candidate = json_dir / candidate
        elif (REPO_ROOT / candidate).is_file():
            candidate = REPO_ROOT / candidate
    return candidate if candidate.is_file() else None


def export_email_images(data: dict, json_dir: Path, out_dir: Path, pt_url: str) -> dict[str, tuple[str, int, int]]:
    """Save lightweight JPEGs into out_dir/img/ for email clients and return {num: (url, disp_w, disp_h)}."""
    try:
        from PIL import Image
    except Exception:
        return {}

    img_dir = out_dir / "img"
    result: dict[str, tuple[str, int, int]] = {}
    for idx, story in enumerate(data.get("stories", []), 1):
        num = str(story.get("num") or f"{idx:02d}")
        src = _resolve_snip_path(story, json_dir)
        if not src:
            continue
        try:
            with Image.open(src) as im:
                rgb = im.convert("RGB")
                w, h = rgb.size
                if w <= 0 or h <= 0:
                    continue
                if idx == 1:
                    save_max_w = 544
                    disp_w = min(w, 544)
                    quality = 82
                else:
                    save_max_w = 240
                    disp_w = min(w, 120)
                    quality = 80
                if w > save_max_w:
                    new_h = round(h * (save_max_w / w))
                    rgb = rgb.resize((save_max_w, new_h), Image.Resampling.LANCZOS)
                disp_h = round(h * (disp_w / w))
                img_dir.mkdir(parents=True, exist_ok=True)
                dest = img_dir / f"{num}.jpg"
                rgb.save(dest, format="JPEG", quality=quality, optimize=True)
                result[num] = (f"{pt_url}img/{num}.jpg", disp_w, disp_h)
        except Exception:
            continue
    return result


def first_sentence(text: str, max_chars: int = 165) -> str:
    """Return the first sentence of text, trimmed cleanly at a word boundary."""
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    if not clean:
        return ""
    m = re.match(r"(.+?[.!?])(?:\s|$)", clean)
    sent = m.group(1).strip() if m else clean
    if len(sent) <= max_chars:
        return sent
    return sent[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def region_badge_style(region_pt: str) -> tuple[str, str]:
    """Return (background_hex, text_hex) for a region badge."""
    low = region_pt.lower()
    if "angola" in low:
        return "#0078bf", "#ffffff"
    if "áfrica" in low or "africa" in low:
        return "#ff48b0", "#ffffff"
    return "#e8e0cc", "#12204a"


def why_first_line(why_val: str | list[str], max_chars: int = 190) -> str:
    """Return 1-2 concise lines from why_pt joined for the email lead callout."""
    if isinstance(why_val, list):
        lines = [str(x).strip() for x in why_val if str(x).strip()]
    else:
        lines = [x.strip() for x in str(why_val or "").splitlines() if x.strip()]
    if not lines:
        return ""
    joined = lines[0]
    if len(lines) > 1 and len(joined) + 1 + len(lines[1]) <= max_chars:
        joined = f"{joined} {lines[1]}"
    if len(joined) <= max_chars:
        return joined
    return joined[:max_chars].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def render_email_html(data: dict, preview: bool, email_images: dict[str, tuple[str, int, int]] | None = None) -> str:
    date = data["date"]
    base = PREVIEW_BASE if preview else LIVE_BASE
    pt_url = f"{base}/{date}/"
    en_url = f"{base}/{date}/en/"
    still_url = f"{pt_url}kanda-still.png"
    dot_date = f"{date[8:10]}.{date[5:7]}.{date[0:4]}"
    date_parts = data["date_pt"].split()
    badge_date = esc(" ".join(date_parts[1:]).upper() if len(date_parts) >= 4 else data["date_pt"].upper())
    ed = esc(data["edition"])
    win_pt = esc(data["window_pt"])
    tldr_pt = esc(data["tldr_pt"])
    stories = data["stories"]
    count = len(stories)
    images = email_images or {}

    wx = data.get("weather")
    wx_line = ""
    if wx:
        wx_line = (
            f'<div style="margin-top:6px;font-family:\'Courier New\',Courier,monospace;font-size:12px;'
            f'color:#33406a;">Luanda &middot; {esc(wx["temp_pt"])}&deg;C &middot; {esc(wx["cond_pt"])}</div>\n'
        )

    lead_card_html = ""
    other_rows_html: list[str] = []
    for i, s in enumerate(stories, 1):
        num = esc(s.get("num") or f"{i:02d}")
        num_key = str(s.get("num") or f"{i:02d}")
        region_pt = s.get("email_tag_pt") or s.get("region_pt", "Mundo")
        bg_hex, fg_hex = region_badge_style(region_pt)
        reg_upper = esc(region_pt.upper())
        title_pt = esc(s.get("email_line_pt") or s["title_pt"])
        src_name = esc(s.get("source_name", ""))
        src_date = esc(s.get("source_date_pt", ""))
        story_url = esc(f"{pt_url}#n{num_key}")
        img_info = images.get(num_key)

        if i == 1:
            img_block = ""
            if img_info:
                img_u, img_w, img_h = img_info
                img_block = (
                    f'<tr><td style="padding:12px 16px 0;">'
                    f'<a href="{story_url}" style="display:block;text-decoration:none;">'
                    f'<img src="{esc(img_u)}" width="{img_w}" height="{img_h}" alt="{title_pt}" '
                    f'style="display:block;width:100%;max-width:544px;height:auto;border:1px solid #12204a;">'
                    f"</a></td></tr>\n"
                )
            why_txt = esc(why_first_line(s.get("why_pt", "")))
            why_block = ""
            if why_txt:
                why_block = (
                    f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="margin-top:12px;">'
                    f'<tr><td style="background:#f5efe1;border-left:4px solid #ff48b0;padding:10px 14px;'
                    f'font-family:Arial,Helvetica,sans-serif;font-size:14px;line-height:20px;color:#12204a;">'
                    f'<b>Nota Kanda:</b> {why_txt}</td></tr></table>\n'
                )
            src_meta = f"{src_name} &middot; {src_date}" if src_date else src_name
            lead_card_html = (
                '<tr><td class="p" style="padding:18px 28px 6px;">\n'
                '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
                'style="background:#fffaf0;border:2px solid #12204a;border-top:5px solid #0078bf;" bgcolor="#fffaf0">\n'
                '<tr><td style="padding:12px 16px 0;">\n'
                '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>\n'
                '<td style="font-family:\'Courier New\',Courier,monospace;font-size:12px;vertical-align:middle;">'
                f'<span style="background:#12204a;color:#ffe800;padding:2px 6px;font-weight:bold;">{num}</span>&nbsp;'
                f'<span style="background:{bg_hex};color:{fg_hex};padding:2px 7px;font-weight:bold;letter-spacing:1px;">{reg_upper}</span>'
                "</td>\n"
                f'<td align="right" style="font-family:\'Courier New\',Courier,monospace;font-size:11px;color:#33406a;vertical-align:middle;">{src_meta}</td>\n'
                "</tr></table>\n"
                "</td></tr>\n"
                f"{img_block}"
                '<tr><td style="padding:14px 16px 16px;font-family:Arial,Helvetica,sans-serif;">\n'
                f'<div style="font-size:20px;line-height:26px;font-weight:bold;"><a href="{story_url}" style="color:#005b93;text-decoration:none;">{title_pt}</a></div>\n'
                f'<p style="margin:10px 0 0;font-size:15px;line-height:22px;color:#12204a;">{esc(s["brief_pt"])}</p>\n'
                f"{why_block}"
                f'<div style="margin-top:12px;font-size:14px;font-weight:bold;"><a href="{story_url}" style="color:#005b93;text-decoration:none;">Ler hist&oacute;ria completa e fonte &rarr;</a></div>\n'
                "</td></tr>\n"
                "</table>\n"
                "</td></tr>\n"
            )
            continue

        border_rule = "" if i == count else "border-bottom:1px solid #dfd6c1;"
        hook = esc(first_sentence(s.get("brief_pt", "")))
        thumb_cell = ""
        if img_info:
            img_u, _, img_h = img_info
            disp_h = round(img_h * (120 / img_info[1])) if img_info[1] else 75
            thumb_cell = (
                f'<td class="thumb-col" width="134" valign="top" style="width:134px;padding-right:14px;">'
                f'<a href="{story_url}" style="display:block;text-decoration:none;">'
                f'<img class="thumb-img" src="{esc(img_u)}" width="120" height="{disp_h}" alt="{title_pt}" '
                f'style="display:block;width:120px;height:auto;border:2px solid #12204a;">'
                f"</a></td>\n"
            )
        hook_html = (
            f'<div style="margin-top:4px;font-size:13px;line-height:19px;color:#33406a;">{hook}</div>'
            if hook
            else ""
        )
        other_rows_html.append(
            f'<tr><td style="padding:14px 16px;{border_rule}">\n'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>\n'
            f"{thumb_cell}"
            '<td valign="top" style="font-family:Arial,Helvetica,sans-serif;">\n'
            '<div style="font-family:\'Courier New\',Courier,monospace;font-size:11px;line-height:16px;margin-bottom:4px;">'
            f'<span style="background:#12204a;color:#ffe800;padding:1px 5px;font-weight:bold;">{num}</span>&nbsp;'
            f'<span style="background:{bg_hex};color:{fg_hex};padding:1px 6px;font-weight:bold;letter-spacing:1px;">{reg_upper}</span>&nbsp;'
            f'<span style="color:#33406a;">{src_name}</span></div>\n'
            f'<div style="font-size:15px;line-height:20px;font-weight:bold;"><a href="{story_url}" style="color:#12204a;text-decoration:none;">{title_pt}</a></div>\n'
            f"{hook_html}\n"
            "</td>\n"
            "</tr></table>\n"
            "</td></tr>\n"
        )

    others_section = ""
    if other_rows_html:
        others_section = (
            '<tr><td class="p" style="padding:16px 28px 6px;">\n'
            '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border:2px solid #12204a;background:#fffaf0;" bgcolor="#fffaf0">\n'
            f'<tr><td style="padding:8px 16px;background:#005b93;font-family:\'Courier New\',Courier,monospace;font-size:12px;letter-spacing:2px;color:#ffffff;" bgcolor="#005b93"><span style="background:#ffe800;color:#12204a;padding:1px 6px;font-weight:bold;">DESTAQUES</span> &nbsp;TAMB&Eacute;M NESTA EDI&Ccedil;&Atilde;O &middot; {badge_date}</td></tr>\n'
            f'{"".join(other_rows_html)}'
            "</table>\n"
            "</td></tr>\n"
        )

    wa_share_msg = urllib.parse.quote(f"AI Newsletter by Kanda IA · Edição {data['edition']} — {pt_url}")
    wa_share_url = f"https://wa.me/?text={wa_share_msg}"

    return (
        '<!DOCTYPE html>\n'
        '<html lang="pt" xmlns="http://www.w3.org/1999/xhtml">\n'
        "<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '<meta name="color-scheme" content="light">\n'
        '<meta name="supported-color-schemes" content="light">\n'
        f"<title>AI Newsletter by Kanda IA · {esc(data['date_pt'])}</title>\n"
        "<style>\n"
        "@media (max-width:620px){.w{width:100%!important}.p{padding-left:16px!important;padding-right:16px!important}.h1{font-size:26px!important;line-height:32px!important}.thumb-col{width:96px!important;padding-right:10px!important}.thumb-img{width:96px!important;height:auto!important}}\n"
        "a{text-decoration:none}\n"
        "</style>\n"
        "</head>\n"
        '<body style="margin:0;padding:0;background:#ebe3cf;" bgcolor="#ebe3cf">\n'
        f'<div style="display:none;max-height:0;overflow:hidden;color:#ebe3cf;">{tldr_pt}</div>\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ebe3cf" style="background:#ebe3cf;">\n'
        '<tr><td align="center" style="padding:24px 10px;">\n'
        '<table role="presentation" class="w" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px;background:#f5efe1;border:2px solid #12204a;" bgcolor="#f5efe1">\n'
        '<tr><td class="p" style="padding:10px 28px;background:#12204a;border-bottom:3px solid #ff48b0;" bgcolor="#12204a">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>\n'
        f'<td style="font-family:\'Courier New\',Courier,monospace;font-size:12px;letter-spacing:1.5px;color:#ffffff;">AI NEWSLETTER BY KANDA <span style="color:#ffe800;font-weight:bold;">IA</span> <span style="color:#c9d0e6;">// ED. {ed} &middot; {dot_date}</span></td>\n'
        f'<td align="right" style="font-family:\'Courier New\',Courier,monospace;font-size:11px;white-space:nowrap;"><a href="{pt_url}" style="color:#ffe800;font-weight:bold;">Ler no site</a> <span style="color:#c9d0e6;">&middot;</span> <a href="{en_url}" style="color:#ffe800;font-weight:bold;">EN</a></td>\n'
        "</tr></table>\n"
        "</td></tr>\n"
        '<tr><td class="p" style="padding:24px 28px 6px;">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>\n'
        '<td style="vertical-align:middle;font-family:Arial,Helvetica,sans-serif;">\n'
        '<div class="h1" style="font-size:32px;line-height:36px;font-weight:bold;color:#005b93;text-transform:uppercase;">AI Newsletter</div>\n'
        '<div style="font-size:18px;font-weight:bold;color:#ff48b0;margin-top:4px;">by Kanda <span style="background:#ffe800;color:#12204a;padding:0 4px;">IA</span></div>\n'
        "</td>\n"
        f'<td width="72" style="vertical-align:top;" align="right"><img src="{still_url}" width="64" height="64" alt="Kanda IA" style="display:block;border:0;"></td>\n'
        "</tr></table>\n"
        "</td></tr>\n"
        '<tr><td class="p" style="padding:10px 28px 4px;font-family:Arial,Helvetica,sans-serif;">\n'
        '<div style="font-size:22px;line-height:28px;font-weight:bold;color:#12204a;">Olá,</div>\n'
        f'<p style="margin:8px 0 0;font-size:16px;line-height:24px;color:#12204a;">J&aacute; saiu a edi&ccedil;&atilde;o {ed} da <b style="color:#005b93;">AI Newsletter by Kanda IA</b>, com as not&iacute;cias de IA de {win_pt}.</p>\n'
        f"{wx_line}"
        "</td></tr>\n"
        f"{lead_card_html}"
        f"{others_section}"
        '<tr><td class="p" style="padding:22px 28px 4px;">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">\n'
        f'<tr><td align="center" bgcolor="#ffe800" style="background:#ffe800;border:2px solid #12204a;padding:16px 10px;"><a href="{pt_url}" style="font-family:\'Courier New\',Courier,monospace;font-size:18px;font-weight:bold;letter-spacing:1px;color:#12204a;display:block;">LER A EDI&Ccedil;&Atilde;O COMPLETA &rarr;</a></td></tr>\n'
        "</table>\n"
        "</td></tr>\n"
        '<tr><td class="p" style="padding:14px 28px 16px;font-family:Arial,Helvetica,sans-serif;border-top:2px dotted #0078bf;">'
        f'<p style="margin:6px 0 0;font-size:14px;line-height:20px;color:#33406a;">Conheces algu&eacute;m que ia gostar? Reencaminha este email ou <a href="{wa_share_url}" style="color:#005b93;font-weight:bold;">partilha no WhatsApp &rarr;</a></p>'
        "</td></tr>\n"
        '<tr><td class="p" style="padding:20px 28px 6px;font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#ffe800;" bgcolor="#12204a">Aprender, experimentar e partilhar.</td></tr>\n'
        '<tr><td class="p" style="padding:6px 28px 24px;font-family:\'Courier New\',Courier,monospace;font-size:11px;line-height:18px;color:#c9d0e6;background:#12204a;" bgcolor="#12204a">\n'
        '<a href="https://kandaia.ao/" style="color:#ffe800;">kandaia.ao</a> &nbsp;&middot;&nbsp; <a href="mailto:info@kandaia.ao" style="color:#ffe800;">info@kandaia.ao</a><br>\n'
        "Kanda IA &middot; Sem an&uacute;ncios ou rastreadores. &middot; #KandaIA<br>\n"
        'Para deixar de receber, responde com <b style="color:#ff48b0;">SAIR</b>.\n'
        "</td></tr>\n"
        '<tr><td style="height:6px;line-height:6px;font-size:0;background:#ff48b0;" bgcolor="#ff48b0">&nbsp;</td></tr>\n'
        "</table>\n"
        "</td></tr></table>\n"
        "</body></html>\n"
    )


def render_whatsapp(data: dict, lang: str, preview: bool) -> str:
    date = data["date"]
    base = PREVIEW_BASE if preview else LIVE_BASE
    url = f"{base}/{date}/en/" if lang == "en" else f"{base}/{date}/"
    ed = data["edition"]
    top = data["stories"][:3]
    if lang == "en":
        bullets = "\n".join(f"• {s['title_en']}" for s in top)
        return (
            f"AI Newsletter by Kanda IA · Edition {ed}\n\n"
            f"{bullets}\n\n"
            f"Read all {len(data['stories'])} stories with original sources:\n{url}\n\n"
            f"#KandaIA"
        )
    bullets = "\n".join(f"• {s['title_pt']}" for s in top)
    return (
        f"AI Newsletter by Kanda IA · Edição {ed}\n\n"
        f"{bullets}\n\n"
        f"Lê as {len(data['stories'])} histórias com fontes originais:\n{url}\n\n"
        f"#KandaIA"
    )


def export_preview_source(data: dict, json_dir: Path, out_dir: Path) -> None:
    """Persist a portable edition.json and relative snips/ inside preview out_dir."""
    portable = copy.deepcopy(data)
    snips_dir = out_dir / "snips"
    for idx, story in enumerate(portable.get("stories") or [], 1):
        if not isinstance(story, dict):
            continue
        num = str(story.get("num") or f"{idx:02d}")
        src = _resolve_snip_path(story, json_dir)
        if src:
            snips_dir.mkdir(parents=True, exist_ok=True)
            ext = src.suffix.lower() or ".jpg"
            dest = snips_dir / f"{num}{ext}"
            if src.resolve() != dest.resolve():
                shutil.copy2(src, dest)
            story["snip_path"] = f"snips/{dest.name}"
    (out_dir / "edition.json").write_text(
        json.dumps(portable, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def build_edition(json_path: Path, out_dir: Path, template_path: Path, preview: bool) -> None:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    parts = extract_template_parts(template_path)
    json_dir = json_path.resolve().parent

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "en").mkdir(parents=True, exist_ok=True)

    base = PREVIEW_BASE if preview else LIVE_BASE
    pt_url = f"{base}/{data['date']}/"
    email_images = export_email_images(data, json_dir, out_dir, pt_url)

    (out_dir / "index.html").write_text(render_web_page(data, parts, json_dir, "pt", preview), encoding="utf-8")
    (out_dir / "en" / "index.html").write_text(render_web_page(data, parts, json_dir, "en", preview), encoding="utf-8")
    (out_dir / "email.html").write_text(render_email_html(data, preview, email_images), encoding="utf-8")
    (out_dir / "whatsapp-pt.txt").write_text(render_whatsapp(data, "pt", preview), encoding="utf-8")
    (out_dir / "whatsapp-en.txt").write_text(render_whatsapp(data, "en", preview), encoding="utf-8")

    if DEFAULT_STILL.is_file():
        shutil.copy2(DEFAULT_STILL, out_dir / "kanda-still.png")

    stories = data.get("stories") or []
    if stories:
        snip_path = stories[0].get("snip_path")
        if snip_path:
            candidate = Path(snip_path)
            if not candidate.is_absolute():
                if (json_dir / candidate).is_file():
                    candidate = json_dir / candidate
                elif (REPO_ROOT / candidate).is_file():
                    candidate = REPO_ROOT / candidate
            if candidate.is_file():
                try:
                    from PIL import Image

                    with Image.open(candidate) as im:
                        im = im.convert("RGB")
                        if im.width > 720:
                            new_h = round(im.height * (720 / im.width))
                            im = im.resize((720, new_h), Image.LANCZOS)
                        im.save(out_dir / "cover.webp", "WEBP", quality=82, method=6)
                except Exception:
                    pass

    if preview:
        export_preview_source(data, json_dir, out_dir)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build Kanda IA newsletter edition outputs.")
    parser.add_argument("edition_json", type=Path, help="Path to edition JSON file")
    parser.add_argument("--out", type=Path, required=True, help="Output directory")
    parser.add_argument("--preview", action="store_true", help="Add noindex, omit signup.js, use kanda-preview URLs")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE, help="Reference Riso edition HTML")
    args = parser.parse_args()

    build_edition(args.edition_json, args.out, args.template, args.preview)
    print(f"Built edition into {args.out} (preview={args.preview})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
