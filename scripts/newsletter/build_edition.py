#!/usr/bin/env python3
"""Build a Riso Mainframe Kanda IA newsletter edition (web PT/EN, email HTML, WhatsApp)."""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
import shutil
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TEMPLATE = REPO_ROOT / "newsletter" / "2026-12-18" / "index.html"
DEFAULT_STILL = REPO_ROOT / "newsletter" / "2026-12-18" / "kanda-still.png"
LIVE_BASE = "https://kandaia.ao/newsletter"
PREVIEW_BASE = "https://bayyurt.github.io/kanda-preview/nl"


def extract_template_parts(template_path: Path) -> dict[str, str]:
    """Extract shared CSS, SVGs, and inline scripts from an existing Riso edition."""
    text = template_path.read_text(encoding="utf-8")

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
        f'<article class="card"><span class="tape {esc(tape)}" aria-hidden="true"></span>'
        f'<div class="strip"><span><span lang="pt">{reg_pt}</span><span lang="en">{reg_en}</span></span>'
        f'<span class="sid">p. {num}</span></div>'
        f'<div class="cb"><h3><span class="num">{num}</span>'
        f'<span lang="pt">{title_pt}</span><span lang="en">{title_en}</span></h3>'
        f"{shot_html}"
        f'<a class="cap" href="{url}" rel="noopener" target="_blank">'
        f'<span lang="pt">{src_name} · {date_pt}</span><span lang="en">{src_name} · {date_en}</span></a>'
        f'<p class="brief"><span lang="pt">{brief_pt}</span><span lang="en">{brief_en}</span></p>'
        f'<p class="why"><b><span lang="pt">Porque importa:</span><span lang="en">Why it matters:</span></b> '
        f'<span lang="pt">{why_pt}</span><span lang="en">{why_en}</span></p>'
        f'<div class="meta"><span class="who"><span lang="pt">{src_name} · {date_pt}</span>'
        f'<span lang="en">{src_name} · {date_en}</span></span>'
        f'<span class="links"><a href="{url}" rel="noopener" target="_blank">{src_name}</a></span></div>'
        f"</div></article>"
    )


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

    signup_script = "" if preview else '<script src="/assets/signup.js?v=7" defer></script>'
    style_html = parts["style"]
    if ".ba{" not in style_html:
        style_html = style_html.replace(
            ".bt{color:#fff;text-decoration:none}",
            ".bt{color:#fff;text-decoration:none}.ba{color:#ffe800;text-decoration:none;border-bottom:2px solid transparent;padding:2px 0}.ba:hover,.ba:focus-visible{border-bottom-color:#ffe800}",
        )

    return (
        f'<!doctype html><html lang="{lang}" data-lang="{lang}"><head><meta charset="utf-8">\n'
        f"{robots_meta}\n"
        f'<link rel="canonical" href="{canonical}">\n'
        f'<link rel="alternate" hreflang="pt" href="{pt_url}">\n'
        f'<link rel="alternate" hreflang="en" href="{en_url}">\n'
        f'<link rel="alternate" hreflang="x-default" href="{pt_url}">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>AI Newsletter by Kanda IA · {title_date}</title>"
        f'<meta property="og:type" content="article">'
        f'<meta property="og:title" content="AI Newsletter by Kanda IA · {title_date}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="{og_image}">'
        f'<meta name="theme-color" content="#0078bf">{style_html}</head>'
        f'<body><a class="skip" href="#main"><span lang="pt">Saltar para o conteúdo</span><span lang="en">Skip to content</span></a>\n'
        f'<header class="top"><div class="wrap bar"><a class="bt" href="https://kandaia.ao/"><span class="btl">AI NEWSLETTER BY </span>KANDA <b>IA</b></a>'
        f'<a class="ba" href="https://kandaia.ao/newsletter/"><span lang="pt">Arquivo</span><span lang="en">Archive</span></a>'
        f'<span class="bd"><span lang="pt">{date_pt}</span><span lang="en">{date_en}</span></span>'
        f'<span class="lang" role="group" aria-label="Idioma">'
        f'<button type="button" data-l="pt" aria-pressed="{pt_pressed}">PT</button>'
        f'<span class="lang-sep" aria-hidden="true">|</span>'
        f'<button type="button" data-l="en" aria-pressed="{en_pressed}">EN</button></span></div></header>\n'
        f"{wx_html}\n"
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
        f'<button type="button" class="chip active" data-target="top10"><span lang="pt">Top {count}</span><span lang="en">Top {count}</span></button>'
        f'<button type="button" class="chip" data-target="sources"><span lang="pt">Fontes</span><span lang="en">Sources</span></button>'
        f'</div></nav>\n'
        f'<section id="top10" class="sec"><h2 class="sh">{parts["top10_svg"]}<span><span lang="pt">Top {count}</span><span lang="en">Top {count}</span></span><small>{count}</small></h2>'
        f'<p class="note"><span lang="pt">{note_pt}</span><span lang="en">{note_en}</span></p>'
        f"{cards_html}</section>"
        f'<section id="sources" class="sec"><h2 class="sh">{parts["sources_svg"]}<span><span lang="pt">Fontes</span><span lang="en">Sources</span></span><small>{count}</small></h2>'
        f'<ol class="sources">{sources_html}</ol></section></div></main>\n'
        f'<footer class="foot"><div class="wrap col">'
        f'<p class="motto"><span lang="pt">Aprender, experimentar e partilhar.</span><span lang="en">Learn, experiment and share.</span></p>'
        f'<p class="small"><a href="/newsletter/">← Arquivo / Archive</a> · AI Newsletter by Kanda IA · '
        f'<span lang="pt">{date_pt}</span><span lang="en">{date_en}</span> · #KandaIA</p>'
        f"</div></footer>\n"
        f'{parts["scripts"]}{signup_script}</body></html>\n'
    )


def render_email_html(data: dict, preview: bool) -> str:
    date = data["date"]
    base = PREVIEW_BASE if preview else LIVE_BASE
    pt_url = f"{base}/{date}/"
    en_url = f"{base}/{date}/en/"
    en_label = esc(en_url.replace("https://", ""))
    still_url = f"{pt_url}kanda-still.png"
    dot_date = f"{date[8:10]}.{date[5:7]}.{date[0:4]}"
    date_parts = data["date_pt"].split()
    badge_date = esc(" ".join(date_parts[1:]).upper() if len(date_parts) >= 4 else data["date_pt"].upper())
    win_pt = esc(data["window_pt"])
    tldr_pt = esc(data["tldr_pt"])
    count = len(data["stories"])

    rows_html = []
    for i, s in enumerate(data["stories"], 1):
        num = esc(s.get("num") or f"{i:02d}")
        tag = esc(s.get("email_tag_pt") or s.get("region_pt", "Mundo"))
        line = esc(s.get("email_line_pt") or s["title_pt"])
        pad_bottom = "16px" if i == count else "4px"
        pad_top = "14px" if i == 1 else "10px"
        rows_html.append(
            f'<tr><td style="padding:{pad_top} 16px {pad_bottom};font-family:Arial,Helvetica,sans-serif;font-size:15px;line-height:22px;color:#12204a;">'
            f'<span style="background:#12204a;color:#ffe800;font-family:\'Courier New\',monospace;padding:0 4px;">{num}</span>&nbsp; '
            f"<b>{tag}</b> {line}</td></tr>\n"
        )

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
        "@media (max-width:620px){.w{width:100%!important}.p{padding-left:20px!important;padding-right:20px!important}.h1{font-size:26px!important;line-height:32px!important}}\n"
        "a{text-decoration:none}\n"
        "</style>\n"
        "</head>\n"
        '<body style="margin:0;padding:0;background:#ebe3cf;" bgcolor="#ebe3cf">\n'
        f'<div style="display:none;max-height:0;overflow:hidden;color:#ebe3cf;">{tldr_pt}</div>\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" bgcolor="#ebe3cf" style="background:#ebe3cf;">\n'
        '<tr><td align="center" style="padding:24px 10px;">\n'
        '<table role="presentation" class="w" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px;background:#f5efe1;border:2px solid #12204a;" bgcolor="#f5efe1">\n'
        '<tr><td class="p" style="padding:10px 28px;background:#12204a;border-bottom:3px solid #ff48b0;font-family:\'Courier New\',Courier,monospace;font-size:12px;letter-spacing:2px;color:#ffffff;" bgcolor="#12204a">\n'
        f'AI NEWSLETTER BY KANDA <span style="color:#ffe800;font-weight:bold;">IA</span> &nbsp;<span style="color:#c9d0e6;">// {dot_date}</span>\n'
        "</td></tr>\n"
        '<tr><td class="p" style="padding:26px 28px 6px;">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0"><tr>\n'
        '<td style="vertical-align:middle;font-family:Arial,Helvetica,sans-serif;">\n'
        '<div class="h1" style="font-size:32px;line-height:36px;font-weight:bold;color:#005b93;text-transform:uppercase;">AI Newsletter</div>\n'
        '<div style="font-size:18px;font-weight:bold;color:#ff48b0;margin-top:4px;">by Kanda <span style="background:#ffe800;color:#12204a;padding:0 4px;">IA</span></div>\n'
        "</td>\n"
        f'<td width="72" style="vertical-align:top;" align="right"><img src="{still_url}" width="64" height="64" alt="Kanda IA" style="display:block;border:0;"></td>\n'
        "</tr></table>\n"
        "</td></tr>\n"
        '<tr><td class="p" style="padding:14px 28px 4px;font-family:Arial,Helvetica,sans-serif;">\n'
        '<div style="font-size:22px;line-height:28px;font-weight:bold;color:#12204a;">Olá,</div>\n'
        f'<p style="margin:10px 0 0;font-size:16px;line-height:24px;color:#12204a;">Já saiu a nova edição da <b style="color:#005b93;">AI Newsletter by Kanda IA</b>, com as notícias de IA de {win_pt}. Eis o Top {count} desta edição:</p>\n'
        "</td></tr>\n"
        '<tr><td class="p" style="padding:20px 28px 6px;">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border:2px solid #12204a;background:#fffaf0;" bgcolor="#fffaf0">\n'
        f'<tr><td style="padding:8px 16px;background:#005b93;font-family:\'Courier New\',Courier,monospace;font-size:12px;letter-spacing:2px;color:#ffffff;" bgcolor="#005b93"><span style="background:#ffe800;color:#12204a;padding:1px 6px;">DESTAQUES</span> &nbsp;{badge_date}</td></tr>\n'
        f'{"".join(rows_html)}'
        "</table>\n"
        "</td></tr>\n"
        '<tr><td class="p" style="padding:22px 28px 4px;">\n'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0">\n'
        f'<tr><td align="center" bgcolor="#ffe800" style="background:#ffe800;border:2px solid #12204a;padding:16px 10px;"><a href="{pt_url}" style="font-family:\'Courier New\',Courier,monospace;font-size:18px;font-weight:bold;letter-spacing:1px;color:#12204a;display:block;">LER A EDIÇÃO &rarr;</a></td></tr>\n'
        "</table>\n"
        "</td></tr>\n"
        f'<tr><td class="p" style="padding:16px 28px 4px;font-family:Arial,Helvetica,sans-serif;border-top:2px dotted #0078bf;"><p style="margin:12px 0 0;font-size:15px;line-height:22px;color:#12204a;">A edição também está em inglês: <a href="{en_url}" style="color:#ff48b0;font-weight:bold;">{en_label}</a></p></td></tr>\n'
        '<tr><td class="p" style="padding:20px 28px 6px;font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#ffe800;" bgcolor="#12204a">Aprender, experimentar e partilhar.</td></tr>\n'
        '<tr><td class="p" style="padding:6px 28px 24px;font-family:\'Courier New\',Courier,monospace;font-size:11px;line-height:18px;color:#c9d0e6;background:#12204a;" bgcolor="#12204a">\n'
        '<a href="https://kandaia.ao/" style="color:#ffe800;">kandaia.ao</a> &nbsp;&middot;&nbsp; <a href="mailto:info@kandaia.ao" style="color:#ffe800;">info@kandaia.ao</a><br>\n'
        "Kanda IA &middot; Sem anúncios ou rastreadores. &middot; #KandaIA<br>\n"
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


def build_edition(json_path: Path, out_dir: Path, template_path: Path, preview: bool) -> None:
    data = json.loads(json_path.read_text(encoding="utf-8"))
    parts = extract_template_parts(template_path)
    json_dir = json_path.resolve().parent

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "en").mkdir(parents=True, exist_ok=True)

    (out_dir / "index.html").write_text(render_web_page(data, parts, json_dir, "pt", preview), encoding="utf-8")
    (out_dir / "en" / "index.html").write_text(render_web_page(data, parts, json_dir, "en", preview), encoding="utf-8")
    (out_dir / "email.html").write_text(render_email_html(data, preview), encoding="utf-8")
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
