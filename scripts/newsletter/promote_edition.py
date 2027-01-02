#!/usr/bin/env python3
"""Promote a reviewed Kanda IA newsletter edition.json to live kandaia.ao files."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parents[1]
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_edition import DEFAULT_TEMPLATE, build_edition
from qa_edition import check_edition

MONTH_PT = {
    "01": "Jan", "02": "Fev", "03": "Mar", "04": "Abr", "05": "Mai", "06": "Jun",
    "07": "Jul", "08": "Ago", "09": "Set", "10": "Out", "11": "Nov", "12": "Dez",
}
MONTH_EN = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr", "05": "May", "06": "Jun",
    "07": "Jul", "08": "Aug", "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
}


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def short_pt_en_dates(date_str: str) -> tuple[str, str]:
    yyyy, mm, dd = date_str.split("-")
    day = str(int(dd))
    return f"{day} {MONTH_PT[mm]} {yyyy}", f"{day} {MONTH_EN[mm]} {yyyy}"


def first_sentence(text: str) -> str:
    clean = re.sub(r"\s+", " ", str(text or "")).strip()
    m = re.match(r"(.+?[.!?])(?:\s|$)", clean)
    return m.group(1).strip() if m else clean


def build_archive_card(data: dict) -> str:
    date = data["date"]
    ed = esc(data["edition"])
    title_date = esc(data["title_date"])
    stories = data["stories"]
    pt_parts = [first_sentence(s["brief_pt"]) for s in stories[:3]]
    en_parts = [first_sentence(s["brief_en"]) for s in stories[:3]]
    sum_pt = esc(" ".join(p for p in pt_parts if p))
    sum_en = esc(" ".join(p for p in en_parts if p))

    return (
        f'<article class="card"><a class="nl-thumb" href="/newsletter/{date}/" '
        f'data-en-href="/newsletter/{date}/en/">'
        f'<img src="/newsletter/{date}/cover.webp" alt="AI Newsletter by Kanda IA · {title_date}" '
        f'loading="eager" decoding="async"></a><div class="nl-copy"><div class="label-row">'
        f'<span class="num">ED. {ed}</span><time datetime="{date}">{date}</time></div>'
        f'<h2><a class="nl-title-link" href="/newsletter/{date}/" '
        f'data-en-href="/newsletter/{date}/en/">AI Newsletter by Kanda IA · {title_date}</a></h2>'
        f'<p><span class="pt">{sum_pt}</span><span class="en">{sum_en}</span></p>'
        f'<a class="btn btn-g" href="/newsletter/{date}/" data-en-href="/newsletter/{date}/en/">'
        f'<span class="pt">Ler edição ↗</span><span class="en">Read edition ↗</span></a></div></article>'
    )


def update_archive(data: dict, dry_run: bool) -> bool:
    path = REPO_ROOT / "newsletter" / "index.html"
    text = path.read_text(encoding="utf-8")
    date = data["date"]
    if f"/newsletter/{date}/" in text:
        return False
    marker = '<div class="space-section directory nl-directory">'
    if marker not in text:
        raise RuntimeError(f"Marker not found in {path}")
    updated = text.replace(marker, marker + build_archive_card(data), 1)
    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True


def update_homepage(data: dict, dry_run: bool) -> bool:
    path = REPO_ROOT / "index.html"
    text = path.read_text(encoding="utf-8")
    date = data["date"]
    ed = str(data["edition"])
    title_date = esc(data["title_date"])
    yyyy, mm, dd = date.split("-")
    cartaz_pt = f"{int(dd):02d} {MONTH_PT[mm].upper()}"
    cartaz_en = f"{int(dd):02d} {MONTH_EN[mm].upper()}"
    stories = data["stories"]
    archive_count = sum(1 for d in (REPO_ROOT / "newsletter").iterdir() if d.is_dir())

    cover_w, cover_h = 720, 480
    cover_file = REPO_ROOT / "newsletter" / date / "cover.webp"
    if cover_file.is_file():
        try:
            from PIL import Image

            with Image.open(cover_file) as im:
                cover_w, cover_h = im.size
        except Exception:
            pass

    bullets: list[str] = []
    for idx, s in enumerate(stories[:3], 1):
        reg_pt = s.get("region_pt", "Mundo")
        reg_en = s.get("region_en", "World")
        if idx == 1 or "angola" in reg_pt.lower():
            tag_html = '<span class="nl-tag ao">Angola</span>'
        elif idx == 2 or "áfrica" in reg_pt.lower() or "africa" in reg_en.lower():
            tag_html = f'<span class="nl-tag af"><span class="pt">{esc(reg_pt)}</span><span class="en">{esc(reg_en)}</span></span>'
        else:
            tag_html = f'<span class="nl-tag"><span class="pt">{esc(reg_pt)}</span><span class="en">{esc(reg_en)}</span></span>'
        bullets.append(
            f'        <li>{tag_html}<span><span class="pt">{esc(s["title_pt"])}.</span>'
            f'<span class="en">{esc(s["title_en"])}.</span></span></li>'
        )

    aside_html = (
        '<aside class="holo featured hero-nl theme-cartaz" id="ultima-edicao" aria-labelledby="home-latest-nl">\n'
        '      <div class="cartaz-head">\n'
        f'        <span class="cartaz-kicker"><span class="pt">AI Newsletter · Ed. {esc(ed)}</span><span class="en">AI Newsletter · Ed. {esc(ed)}</span></span>\n'
        f'        <span class="cartaz-count"><span class="pt">{esc(cartaz_pt)}</span><span class="en">{esc(cartaz_en)}</span></span>\n'
        '      </div>\n'
        '      <div class="cartaz-clip">\n'
        '        <span class="riso-tape" aria-hidden="true"></span>\n'
        f'        <a class="nl-feature-media" href="/newsletter/{date}/" data-en-href="/newsletter/{date}/en/">\n'
        f'          <img src="/newsletter/{date}/cover.webp" width="{cover_w}" height="{cover_h}" loading="eager" decoding="sync" alt="AI Newsletter by Kanda IA · {title_date}">\n'
        '        </a>\n'
        '      </div>\n'
        f'      <h2 id="home-latest-nl" class="sr-only"><a class="nl-title-link" href="/newsletter/{date}/" data-en-href="/newsletter/{date}/en/">AI Newsletter · <span class="pt">Ed. {esc(ed)}</span><span class="en">Ed. {esc(ed)}</span></a></h2>\n'
        '      <ul class="nl-feature-points">\n'
        + "\n".join(bullets)
        + "\n      </ul>\n"
        '      <div class="nl-feature-actions">\n'
        f'        <a class="btn" href="/newsletter/{date}/" data-en-href="/newsletter/{date}/en/"><span class="pt">Ler edição {esc(ed)} ↗</span><span class="en">Read edition {esc(ed)} ↗</span></a>\n'
        f'        <a class="text-link" href="/newsletter/"><span class="pt">Arquivo ({archive_count}) →</span><span class="en">Archive ({archive_count}) →</span></a>\n'
        '      </div>\n'
        '    </aside>'
    )

    updated = re.sub(
        r'<span class="y"><span class="pt">Ed\. \d+ · Seg · Qua · Sex</span><span class="en">Ed\. \d+ · Mon · Wed · Fri</span></span>',
        f'<span class="y"><span class="pt">Ed. {esc(ed)} · Seg · Qua · Sex</span><span class="en">Ed. {esc(ed)} · Mon · Wed · Fri</span></span>',
        text,
        count=1,
    )
    updated = re.sub(
        r'<span class="riso-vtext">ED\. \d+ · RISO PRINT</span>',
        f'<span class="riso-vtext">ED. {esc(ed)} · RISO PRINT</span>',
        updated,
        count=1,
    )
    updated, n_aside = re.subn(
        r'<aside class="holo featured hero-nl(?:\s+theme-cartaz)?" id="ultima-edicao".*?</aside>',
        lambda _m: aside_html,
        updated,
        count=1,
        flags=re.S,
    )
    if n_aside != 1:
        raise RuntimeError("Could not find #ultima-edicao aside in index.html")
    updated = re.sub(
        r'<a class="text-link" href="/newsletter/\d{4}-\d{2}-\d{2}/" data-en-href="/newsletter/\d{4}-\d{2}-\d{2}/en/"><span class="pt">Ler (?:a última edição \(Ed\. \d+\)|Ed\. \d+) →</span><span class="en">Read (?:the latest edition \(Ed\. \d+\)|Ed\. \d+) →</span></a>',
        f'<a class="text-link" href="/newsletter/{date}/" data-en-href="/newsletter/{date}/en/"><span class="pt">Ler Ed. {esc(ed)} →</span><span class="en">Read Ed. {esc(ed)} →</span></a>',
        updated,
        count=1,
    )
    if updated == text:
        return False
    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True


def update_ig_page(data: dict, dry_run: bool) -> bool:
    path = REPO_ROOT / "ig" / "index.html"
    text = path.read_text(encoding="utf-8")
    date = data["date"]
    updated, n = re.subn(
        r'<a class="btn ig-primary" href="https://kandaia\.ao/newsletter/\d{4}-\d{2}-\d{2}/" data-en-href="https://kandaia\.ao/newsletter/\d{4}-\d{2}-\d{2}/en/">',
        f'<a class="btn ig-primary" href="https://kandaia.ao/newsletter/{date}/" data-en-href="https://kandaia.ao/newsletter/{date}/en/">',
        text,
        count=1,
    )
    if n != 1:
        raise RuntimeError("Could not find .ig-primary link in ig/index.html")
    if updated == text:
        return False
    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True


def update_sitemap(data: dict, dry_run: bool) -> bool:
    path = REPO_ROOT / "sitemap.xml"
    text = path.read_text(encoding="utf-8")
    date = data["date"]
    updated = re.sub(
        r"<url><loc>https://kandaia\.ao/newsletter/</loc><lastmod>[^<]+</lastmod></url>",
        f"<url><loc>https://kandaia.ao/newsletter/</loc><lastmod>{date}</lastmod></url>",
        text,
        count=1,
    )
    pt_entry = f"  <url><loc>https://kandaia.ao/newsletter/{date}/</loc><lastmod>{date}</lastmod></url>"
    en_entry = f"  <url><loc>https://kandaia.ao/newsletter/{date}/en/</loc><lastmod>{date}</lastmod></url>"
    if f"https://kandaia.ao/newsletter/{date}/<" not in updated:
        anchor = f"<url><loc>https://kandaia.ao/newsletter/</loc><lastmod>{date}</lastmod></url>"
        updated = updated.replace(anchor, f"{anchor}\n{pt_entry}\n{en_entry}", 1)
    if updated == text:
        return False
    if not dry_run:
        path.write_text(updated, encoding="utf-8")
    return True



def update_feed(dry_run: bool) -> bool:
    """Regenerate feed.xml from the published newsletter editions and blog posts."""
    import sys
    scripts_dir = REPO_ROOT / "scripts"
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))
    import build_feed
    path = REPO_ROOT / "feed.xml"
    new_text = build_feed.build()
    old_text = path.read_text(encoding="utf-8") if path.is_file() else ""
    if new_text == old_text:
        return False
    if not dry_run:
        path.write_text(new_text, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description="Promote an edition.json to live kandaia.ao.")
    parser.add_argument("edition_json", type=Path, help="Path to edition.json")
    parser.add_argument("--dry-run", action="store_true", help="Check and report without writing files")
    args = parser.parse_args()

    data = json.loads(args.edition_json.read_text(encoding="utf-8"))
    date = data["date"]
    out_dir = REPO_ROOT / "newsletter" / date

    if not args.dry_run:
        build_edition(args.edition_json, out_dir, DEFAULT_TEMPLATE, preview=False)
        errors = check_edition(out_dir, preview=False)
        if errors:
            for err in errors:
                print(f"ERROR: {err}")
            return 1
        print(f"Built & QA passed: {out_dir}")
    else:
        print(f"[DRY-RUN] Would build & QA: {out_dir}")

    changed = {
        "newsletter/index.html": update_archive(data, args.dry_run),
        "index.html": update_homepage(data, args.dry_run),
        "ig/index.html": update_ig_page(data, args.dry_run),
        "sitemap.xml": update_sitemap(data, args.dry_run),
        "feed.xml": update_feed(args.dry_run),
    }
    for name, did_change in changed.items():
        status = "would update" if args.dry_run else "updated"
        print(f"  {name}: {status if did_change else 'unchanged'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
