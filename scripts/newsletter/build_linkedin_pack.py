#!/usr/bin/env python3
"""Generate a Riso Mainframe LinkedIn PDF carousel pack (12 slides + PDF + contact sheet + PT-AO copy + preview)."""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from build_ig_pack import (
    _compact_if_overflow,
    _ensure_period,
    _parse_cover_date,
    assign_story_layouts,
    esc,
    extract_font_faces,
    fetch_story_images,
    load_from_html,
    load_from_json,
    render_carousel_cover_html,
    render_carousel_cta_html,
    render_carousel_story_html,
)
from qa_edition import BANNED_PHRASES, PRIVATE_STRINGS, PROCESS_NOTES

MAX_CAPTION_CHARS = 3000
MAX_PDF_BYTES = 50 * 1024 * 1024
LINKEDIN_PAGE_URL = "https://www.linkedin.com/company/kandaia/"


def build_linkedin_doc_title(edition: dict) -> str:
    """Return the LinkedIn PDF document title (required non-empty by Buffer)."""
    custom = str(edition.get("li_doc_title_pt") or "").strip()
    if custom:
        return custom
    dt = _parse_cover_date(edition)
    day_month_title = dt["day_month"].title()
    date_part = " ".join(p for p in (day_month_title, dt["year"]) if p).strip()
    ed_num = str(edition.get("edition") or "").strip()
    if date_part:
        return f"AI Newsletter by Kanda IA · Ed. {ed_num} ({date_part})"
    return f"AI Newsletter by Kanda IA · Ed. {ed_num}"


def _format_regional_bullet(story: dict) -> str:
    region = str(story.get("region_pt") or "").strip()
    title = str(story.get("title_pt") or "").strip()
    if region and region.lower() != "mundo":
        return f"→ {region}: {title}"
    return f"→ {title}"


def build_linkedin_caption(edition: dict) -> str:
    """Build PT-AO LinkedIn post copy with hook, scannable → bullets, and direct edition URL."""
    custom = str(edition.get("li_caption_pt") or "").strip()
    if custom:
        return custom + "\n"

    stories = edition.get("stories") or []
    regional = [
        s
        for s in stories
        if any(k in str(s.get("region_pt", "")).lower() for k in ("angola", "áfrica", "africa"))
    ]
    world = [s for s in stories if s not in regional]

    hook_override = (
        str(edition.get("li_hook_pt") or "").strip()
        or str(edition.get("ig_hook_pt") or "").strip()
    )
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
        hook_stripped = hook_line.rstrip(".")
        rest = [s for s in stories if str(s.get("title_pt", "")).strip() != hook_stripped]
        featured_world = rest[:3]
        remaining_count = len(rest) - len(featured_world)

    ed_num = str(edition.get("edition") or "").strip()
    date_str = str(edition.get("date") or "").strip()

    blocks: list[str] = []
    if hook_line:
        blocks.append(hook_line)

    bullets: list[str] = []
    for reg_story in remaining_regional:
        bullets.append(_format_regional_bullet(reg_story))
    for world_story in featured_world:
        bullets.append(f"→ {str(world_story.get('title_pt', '')).strip()}")

    intro_lines = [f"A Edição {ed_num} da AI Newsletter by Kanda IA já está no ar. Eis o essencial desta edição:"]
    if bullets:
        intro_lines.extend(bullets)
        blocks.append("\n".join(intro_lines))
    else:
        blocks.append(intro_lines[0])

    also_override = (
        str(edition.get("li_also_pt") or "").strip().rstrip(".")
        or str(edition.get("ig_also_pt") or "").strip().rstrip(".")
    )
    if also_override:
        blocks.append(f"E ainda: {also_override}.")
    elif remaining_count > 0:
        noun = "história" if remaining_count == 1 else "histórias"
        blocks.append(f"E mais {remaining_count} {noun} no carrossel abaixo.")

    blocks.append("Passa os slides abaixo para ler o resumo completo e a Nota Kanda de cada história.")
    blocks.append(
        f"Lê a edição completa com fontes originais e subscreve grátis em https://kandaia.ao/newsletter/{date_str}/"
    )
    blocks.append("Qual destas histórias pesa mais no teu trabalho esta semana?")
    blocks.append("#KandaIA #IAemAngola #IAparaTodos")
    return "\n\n".join(blocks) + "\n"


def build_pdf_from_slides(slide_paths: list[Path], pdf_path: Path) -> int:
    """Combine ordered PNG slides into a single multi-page RGB PDF and return file size in bytes."""
    from PIL import Image

    if not slide_paths:
        raise RuntimeError("No slides provided to build PDF")

    pages = []
    try:
        for sp in slide_paths:
            with Image.open(sp) as im:
                pages.append(im.convert("RGB"))
        pdf_path.parent.mkdir(parents=True, exist_ok=True)
        pages[0].save(
            pdf_path,
            "PDF",
            save_all=True,
            append_images=pages[1:],
            resolution=150.0,
        )
    finally:
        for p in pages:
            p.close()

    if not pdf_path.is_file():
        raise RuntimeError(f"PDF was not written: {pdf_path}")
    size = pdf_path.stat().st_size
    if size <= 0:
        raise RuntimeError(f"PDF is empty: {pdf_path}")
    with pdf_path.open("rb") as fh:
        header = fh.read(4)
    if header != b"%PDF":
        raise RuntimeError(f"Output file does not start with %PDF: {pdf_path}")
    if size > MAX_PDF_BYTES:
        raise RuntimeError(f"PDF exceeds 50 MB limit ({size} bytes): {pdf_path}")
    return size


def build_contact_sheet(slide_paths: list[Path], dest_path: Path, cols: int = 4) -> None:
    """Compose a Riso cream contact sheet grid with navy-bordered slide thumbnails."""
    from PIL import Image, ImageDraw

    if not slide_paths:
        return
    tile_w, tile_h = 420, 525
    gutter = 24
    pad = 32
    border = 2
    rows = math.ceil(len(slide_paths) / cols)
    canvas_w = pad * 2 + cols * tile_w + (cols - 1) * gutter
    canvas_h = pad * 2 + rows * tile_h + (rows - 1) * gutter

    sheet = Image.new("RGB", (canvas_w, canvas_h), (244, 238, 223))  # #f4eedf
    draw = ImageDraw.Draw(sheet)
    navy = (18, 32, 74)  # #12204a

    for idx, sp in enumerate(slide_paths):
        row = idx // cols
        col = idx % cols
        x = pad + col * (tile_w + gutter)
        y = pad + row * (tile_h + gutter)
        with Image.open(sp) as im:
            thumb = im.convert("RGB").resize((tile_w, tile_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x, y))
        draw.rectangle(
            [x - border, y - border, x + tile_w + border - 1, y + tile_h + border - 1],
            outline=navy,
            width=border,
        )

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(dest_path, "PNG", optimize=True)


def check_linkedin_pack_text(caption: str, meta: dict, html_text: str) -> list[str]:
    """Validate LinkedIn pack copy, metadata, and preview HTML against editorial/privacy rules."""
    errors: list[str] = []
    cap_clean = caption.strip()
    if not cap_clean:
        errors.append("caption.txt: LinkedIn caption is empty")
    if len(cap_clean) > MAX_CAPTION_CHARS:
        errors.append(f"caption.txt: exceeds {MAX_CAPTION_CHARS} chars ({len(cap_clean)})")

    meta_str = json.dumps(meta, ensure_ascii=False)
    li_only_banned = ["link na bio", "kandaia.ao/ig", "@kandaia.ao"]
    for label, text in (("caption.txt", caption), ("meta.json", meta_str)):
        low = text.lower()
        for phrase in BANNED_PHRASES:
            if phrase in low:
                errors.append(f"{label}: banned phrase found: {phrase!r}")
        for priv in PRIVATE_STRINGS:
            if priv in low:
                errors.append(f"{label}: private string found: {priv!r}")
        for note in PROCESS_NOTES:
            if note in low:
                errors.append(f"{label}: internal process note found: {note!r}")
        for ig_leak in li_only_banned:
            if ig_leak in low:
                errors.append(f"{label}: Instagram-only text found in LinkedIn pack: {ig_leak!r}")

    html_low = html_text.lower()
    if "noindex" not in html_low:
        errors.append("index.html: preview must include noindex robots meta tag")
    for phrase in BANNED_PHRASES:
        if phrase in html_low:
            errors.append(f"index.html: banned phrase found: {phrase!r}")
    for priv in PRIVATE_STRINGS:
        if priv in html_low:
            errors.append(f"index.html: private string found: {priv!r}")
    for note in PROCESS_NOTES:
        if note in html_low:
            errors.append(f"index.html: internal process note found: {note!r}")

    return errors


def build_linkedin_preview_html(
    edition: dict,
    slide_files: list[str],
    pdf_name: str,
    pdf_bytes: int,
    doc_title: str,
    caption: str,
    layout_labels: list[str] | None = None,
) -> str:
    """Build noindex Riso preview page with swipeable viewer, PDF link, copy fold, and grid."""
    total_slides = len(slide_files)
    labels = layout_labels or []
    slide_entries: list[dict[str, str]] = []
    cards: list[str] = []

    for idx, name in enumerate(slide_files, 1):
        if idx == 1:
            tag = "Capa"
        elif idx == total_slides:
            tag = "Fecho / CTA"
        elif 0 <= idx - 2 < len(labels) and labels[idx - 2]:
            tag = labels[idx - 2].upper()
        else:
            tag = f"Slide {idx:02d}"
        slide_entries.append({"src": f"slides/{name}", "label": f"{idx:02d} / {total_slides:02d} · {tag}"})
        cards.append(
            f'<div class="slide-card">'
            f'<a href="./slides/{esc(name)}" target="_blank">'
            f'<img src="./slides/{esc(name)}" alt="Slide {idx:02d} - {esc(tag)}"></a>'
            f'<div class="slide-cap"><span>{idx:02d} / {total_slides:02d}</span><span>{esc(tag)}</span></div>'
            f'</div>'
        )

    fold_at = 210
    cap_stripped = caption.strip()
    char_count = len(cap_stripped)
    hook_preview = cap_stripped[:fold_at]
    hook_rest = cap_stripped[fold_at:]
    fold_cut_html = (
        f'<span class="fold-cut">…ver mais (~{fold_at})</span><span class="fold-rest">{esc(hook_rest)}</span>'
        if hook_rest
        else ""
    )
    pdf_mb = f"{pdf_bytes / (1024 * 1024):.1f} MB" if pdf_bytes > 0 else "não renderizado"
    slides_json = json.dumps(slide_entries, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="pt-AO">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="robots" content="noindex,nofollow">
  <title>LinkedIn Pack · Edição {esc(edition["edition"])} · Kanda IA</title>
  <style>
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      background: #f4eedf;
      color: #12204a;
      font-family: system-ui, -apple-system, Segoe UI, sans-serif;
      line-height: 1.5;
    }}
    .bar {{
      background: #12204a;
      color: #f4eedf;
      padding: 16px 24px;
      border-bottom: 4px solid #ff48b0;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }}
    .bar strong {{ color: #ffe800; letter-spacing: 0.04em; }}
    .pill {{
      background: #ffe800;
      color: #12204a;
      font-weight: 700;
      font-size: 12px;
      padding: 5px 10px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      border: 2px solid #12204a;
    }}
    .wrap {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 28px 20px 56px;
    }}
    .actions {{
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 12px;
      margin-bottom: 18px;
    }}
    .btn {{
      display: inline-block;
      text-decoration: none;
      background: #ffe800;
      color: #12204a;
      font-weight: 700;
      padding: 11px 18px;
      border: 2.5px solid #12204a;
      box-shadow: 5px 5px 0 #0078bf;
      font-size: 15px;
      cursor: pointer;
    }}
    .btn.alt {{
      background: #fffaf0;
      box-shadow: 5px 5px 0 #12204a;
    }}
    .btn.blue {{
      background: #0078bf;
      color: #fff;
      box-shadow: 4px 4px 0 #ffe800;
      padding: 8px 14px;
      font-size: 13px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .doc-meta {{
      display: inline-flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
      margin-bottom: 24px;
      background: #fffaf0;
      border: 2.5px solid #12204a;
      padding: 10px 14px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 13px;
    }}
    .doc-meta b {{
      background: #12204a;
      color: #ffe800;
      padding: 3px 8px;
      font-size: 11px;
      letter-spacing: 0.06em;
    }}
    h2 {{
      font-size: 17px;
      text-transform: uppercase;
      letter-spacing: 0.08em;
      margin: 30px 0 14px;
      color: #12204a;
      border-bottom: 3px solid #12204a;
      padding-bottom: 6px;
    }}
    .cap-panel {{
      max-width: 780px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }}
    .cap-meta {{
      display: flex;
      flex-wrap: wrap;
      gap: 12px;
      align-items: center;
      font: 700 13px/1.2 ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .fold-box {{
      background: #fffaf0;
      border: 3px solid #12204a;
      box-shadow: 7px 7px 0 #0078bf;
      padding: 18px 20px;
      font-size: 15px;
      line-height: 1.55;
      white-space: pre-wrap;
    }}
    .fold-cut {{
      display: inline-block;
      background: #ff48b0;
      color: #fff;
      font: 700 11px/1 ui-monospace, SFMono-Regular, Menlo, monospace;
      padding: 3px 7px;
      margin: 0 4px;
      vertical-align: middle;
    }}
    .fold-rest {{ opacity: 0.56; }}
    .caption-box {{
      background: #12204a;
      color: #ffe800;
      border: 3px solid #12204a;
      padding: 20px 22px;
      white-space: pre-wrap;
      font: 14px/1.55 ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .viewer {{
      max-width: 560px;
      background: #fffaf0;
      border: 3px solid #12204a;
      box-shadow: 8px 8px 0 #0078bf;
      overflow: hidden;
    }}
    .viewer-stage {{
      position: relative;
      background: #12204a;
      aspect-ratio: 1080/1350;
    }}
    .viewer-stage img {{
      display: block;
      width: 100%;
      height: 100%;
      object-fit: contain;
    }}
    .viewer-bar {{
      padding: 12px 14px;
      border-top: 3px solid #12204a;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      font: 700 13px/1 ui-monospace, SFMono-Regular, Menlo, monospace;
    }}
    .viewer-nav {{
      display: flex;
      gap: 8px;
    }}
    .nav-btn {{
      background: #ffe800;
      color: #12204a;
      border: 2px solid #12204a;
      padding: 7px 14px;
      font: 700 13px/1 ui-monospace, SFMono-Regular, Menlo, monospace;
      cursor: pointer;
    }}
    .nav-btn:disabled {{
      opacity: 0.4;
      cursor: not-allowed;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
      gap: 20px;
    }}
    .slide-card {{
      background: #fffaf0;
      border: 3px solid #12204a;
      box-shadow: 6px 6px 0 #0078bf;
      overflow: hidden;
    }}
    .slide-card img {{
      display: block;
      width: 100%;
      height: auto;
    }}
    .slide-cap {{
      padding: 9px 12px;
      font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
      font-size: 12px;
      font-weight: 700;
      border-top: 2px solid #12204a;
      display: flex;
      justify-content: space-between;
    }}
    .sheet {{
      width: 100%;
      height: auto;
      border: 3px solid #12204a;
      box-shadow: 8px 8px 0 #ff48b0;
      display: block;
    }}
  </style>
</head>
<body>
  <div class="bar">
    <div><strong>KANDA IA</strong> · LinkedIn Pack · Edição {esc(edition["edition"])} ({esc(edition["date_pt"])})</div>
    <div class="pill">PREVIEW ONLY · NOINDEX</div>
  </div>
  <div class="wrap">
    <div class="actions">
      <a class="btn" href="./{esc(pdf_name)}" download>Descarregar PDF Carousel ({total_slides} slides · {esc(pdf_mb)}) →</a>
      <a class="btn alt" href="./caption.txt">Ver caption.txt</a>
      <a class="btn alt" href="./meta.json">Ver meta.json</a>
    </div>
    <div class="doc-meta">
      <b>DOCUMENT TITLE</b>
      <span>{esc(doc_title)}</span>
    </div>

    <h2>Copy do Post (LinkedIn)</h2>
    <div class="cap-panel">
      <div class="cap-meta">
        <span>{char_count} / {MAX_CAPTION_CHARS} caracteres</span>
        <span style="color:#005b93">Corte aproximado &laquo;…ver mais&raquo;: {fold_at} caracteres</span>
        <button type="button" class="btn blue" id="copyBtn">Copiar copy</button>
      </div>
      <div class="fold-box" aria-label="Pré-visualização do corte no LinkedIn">{esc(hook_preview)}{fold_cut_html}</div>
      <pre class="caption-box" id="captionText">{esc(caption)}</pre>
    </div>

    <h2>Visualizador Carousel (PDF · 1080×1350)</h2>
    <div class="viewer" id="viewer" tabindex="0" aria-label="Visualizador de slides do carrossel LinkedIn">
      <div class="viewer-stage">
        <img id="viewerImg" src="./slides/{esc(slide_files[0])}" alt="Slide 01">
      </div>
      <div class="viewer-bar">
        <span id="viewerLabel">01 / {total_slides:02d} · Capa</span>
        <div class="viewer-nav">
          <button type="button" class="nav-btn" id="prevBtn">← Anterior</button>
          <button type="button" class="nav-btn" id="nextBtn">Seguinte →</button>
        </div>
      </div>
    </div>

    <h2>Todos os Slides ({total_slides} · 1080×1350)</h2>
    <div class="grid">{"".join(cards)}</div>

    <h2>Contact Sheet</h2>
    <a href="./contact-sheet.png" target="_blank"><img class="sheet" src="./contact-sheet.png" alt="Contact sheet {total_slides} slides"></a>
  </div>
  <script>
    const slides = {slides_json};
    let idx = 0;
    const imgEl = document.getElementById('viewerImg');
    const lblEl = document.getElementById('viewerLabel');
    const prevBtn = document.getElementById('prevBtn');
    const nextBtn = document.getElementById('nextBtn');
    function showSlide(n) {{
      idx = Math.max(0, Math.min(slides.length - 1, n));
      imgEl.src = slides[idx].src;
      imgEl.alt = slides[idx].label;
      lblEl.textContent = slides[idx].label;
      prevBtn.disabled = idx === 0;
      nextBtn.disabled = idx === slides.length - 1;
    }}
    prevBtn.addEventListener('click', () => showSlide(idx - 1));
    nextBtn.addEventListener('click', () => showSlide(idx + 1));
    document.addEventListener('keydown', (e) => {{
      if (e.key === 'ArrowLeft') showSlide(idx - 1);
      if (e.key === 'ArrowRight') showSlide(idx + 1);
    }});
    showSlide(0);

    const copyBtn = document.getElementById('copyBtn');
    copyBtn.addEventListener('click', async () => {{
      const text = document.getElementById('captionText').textContent;
      try {{
        await navigator.clipboard.writeText(text);
        copyBtn.textContent = 'Copiado!';
        setTimeout(() => copyBtn.textContent = 'Copiar copy', 1600);
      }} catch {{
        copyBtn.textContent = 'Seleciona manualmente';
      }}
    }});
  </script>
</body>
</html>
"""


def render_linkedin_pack(
    edition: dict,
    out_dir: Path,
    media_dir: Path | None = None,
    no_render: bool = False,
    refresh_media: bool = False,
    no_fetch: bool = False,
) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    slides_dir = out_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)

    resolved_media_dir = media_dir or (Path(tempfile.gettempdir()) / f"kanda-media-{edition['date']}")
    if not no_render:
        fetch_story_images(edition, resolved_media_dir, refresh=refresh_media, no_fetch=no_fetch)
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
        ("slide-01-cover.png", render_carousel_cover_html(edition, font_faces, channel="linkedin"))
    ]
    for idx, story in enumerate(stories, 1):
        fname = f"slide-{idx + 1:02d}-story-{idx:02d}.png"
        carousel_jobs.append(
            (
                fname,
                render_carousel_story_html(
                    edition,
                    story,
                    idx + 1,
                    total_slides,
                    font_faces,
                    channel="linkedin",
                ),
            )
        )
    carousel_jobs.append(
        (f"slide-{total_slides:02d}-cta.png", render_carousel_cta_html(edition, font_faces, channel="linkedin"))
    )

    slide_names = [name for name, _ in carousel_jobs]
    pdf_name = f"kanda-newsletter-{edition['date']}-ed{edition['edition']}.pdf"
    pdf_path = out_dir / pdf_name
    doc_title = build_linkedin_doc_title(edition)
    caption = build_linkedin_caption(edition)
    first_comment = str(edition.get("li_first_comment_pt") or "").strip()

    (out_dir / "caption.txt").write_text(caption, encoding="utf-8")

    pdf_bytes = 0
    overflows: list[str] = []
    broken_imgs: list[str] = []

    if not no_render:
        from playwright.sync_api import sync_playwright

        img_check_js = "Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).length"
        slide_paths: list[Path] = []
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)
            for name, doc in carousel_jobs:
                page.set_content(doc, wait_until="load")
                sh = _compact_if_overflow(page, 1350)
                if sh > 1352:
                    overflows.append(f"slides/{name}: scrollHeight={sh} > 1350")
                bad = page.evaluate(img_check_js)
                if bad:
                    broken_imgs.append(f"slides/{name}: {bad} broken image(s)")
                dest = slides_dir / name
                page.screenshot(path=str(dest))
                slide_paths.append(dest)
            browser.close()

        pdf_bytes = build_pdf_from_slides(slide_paths, pdf_path)
        build_contact_sheet(slide_paths, out_dir / "contact-sheet.png", cols=4)
        print(f"Generated {len(slide_paths)} LinkedIn slides + {pdf_name} ({pdf_bytes / (1024 * 1024):.2f} MB)")

    meta = {
        "edition": str(edition["edition"]),
        "date": edition["date"],
        "channel": "linkedin",
        "linkedin_page_url": LINKEDIN_PAGE_URL,
        "document_title": doc_title,
        "pdf_file": pdf_name,
        "pdf_bytes": pdf_bytes,
        "slide_count": len(slide_names),
        "caption_chars": len(caption.strip()),
        "first_comment": first_comment,
        "layouts": layout_labels,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    preview_html = build_linkedin_preview_html(
        edition,
        slide_names,
        pdf_name,
        pdf_bytes,
        doc_title,
        caption,
        layout_labels=layout_labels,
    )
    (out_dir / "preview.html").write_text(preview_html, encoding="utf-8")
    (out_dir / "index.html").write_text(preview_html, encoding="utf-8")

    qa_errors = check_linkedin_pack_text(caption, meta, preview_html)
    if qa_errors:
        print("LINKEDIN QA ERRORS:")
        for err in qa_errors:
            print(f"  {err}")
        return 1
    print(f"LinkedIn QA PASSED: {out_dir}")

    if no_render:
        print(f"Dry LinkedIn pack (no-render) written to {out_dir}")
        return 0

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
    parser = argparse.ArgumentParser(description="Build Kanda IA LinkedIn PDF Carousel pack.")
    parser.add_argument("source", type=Path, help="Path to edition.json or built newsletter/YYYY-MM-DD/index.html")
    parser.add_argument("--out", type=Path, required=True, help="Output directory for the LinkedIn pack")
    parser.add_argument(
        "--media-dir",
        type=Path,
        default=None,
        help="Optional media cache directory (defaults to system temp dir, outside --out)",
    )
    parser.add_argument("--no-render", action="store_true", help="Write caption.txt, meta.json, and preview HTML without rendering PNGs/PDF")
    parser.add_argument("--refresh-media", action="store_true", help="Re-download cached story images")
    parser.add_argument("--no-fetch", action="store_true", help="Skip network image fetching (use local/cache/snip_path only)")
    args = parser.parse_args()

    src = args.source.resolve()
    if src.suffix.lower() == ".json":
        edition = load_from_json(src)
    else:
        edition = load_from_html(src)

    return render_linkedin_pack(
        edition,
        args.out.resolve(),
        media_dir=args.media_dir.resolve() if args.media_dir else None,
        no_render=args.no_render,
        refresh_media=args.refresh_media,
        no_fetch=args.no_fetch,
    )


if __name__ == "__main__":
    raise SystemExit(main())
