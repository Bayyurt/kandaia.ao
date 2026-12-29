"""Shared Riso Mainframe shell for Kanda IA newsletter editions.

Single source of truth imported by build_edition.py and patch_editions.py so every
existing and future edition shares the exact frontpage Riso background, sticky 5-tab
site header (header.top.kanda-site-top), Riso sticker PT | EN buttons, and clickables.
"""

from __future__ import annotations

import html
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SHELL_CSS_PATH = REPO_ROOT / "assets" / "edition-shell.css"
SHELL_JS_PATH = REPO_ROOT / "assets" / "edition-shell.js"

SHELL_CSS_TAG = '<link rel="stylesheet" href="/assets/edition-shell.css?v=1">'
SHELL_JS_TAG = '<script src="/assets/edition-shell.js?v=1" defer></script>'

_KNOT_PATH = (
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

_LOGO_SVG = (
    "<svg class='sym rlogo' viewBox='-14 -8 128 128' width='34' height='34' aria-hidden='true'>"
    f"<defs><path id='kr-ed-top' d='{_KNOT_PATH}'/></defs>"
    "<g class='ink'><use href='#kr-ed-top' fill='none' stroke='#ffe800' stroke-width='15' stroke-linejoin='round'/></g>"
    "<g class='ink' transform='translate(2,1.5)'><use href='#kr-ed-top' fill='none' stroke='#ff48b0' stroke-width='10' stroke-linejoin='round'/>"
    "<circle cx='50' cy='52.37' r='8' fill='#ff48b0'/></g>"
    "<g transform='translate(-1.5,-1)'><use href='#kr-ed-top' fill='none' stroke='#0078bf' stroke-width='4.5' stroke-linejoin='round'/>"
    "<circle cx='50' cy='52.37' r='6.6' fill='#0078bf'/></g></svg>"
)

NAV_ITEMS = [
    ("https://kandaia.ao/aprender/", "Aprender", "Learn", False),
    ("https://kandaia.ao/experimentar/", "Experimentar", "Try it", False),
    ("https://kandaia.ao/comunidade/", "Comunidade", "Community", False),
    ("https://kandaia.ao/newsletter/", "Newsletter", "Newsletter", True),
    ("https://kandaia.ao/blog/", "Blog", "Blog", False),
]


def inline_shell_css_tag() -> str:
    css = SHELL_CSS_PATH.read_text(encoding="utf-8")
    return f'<style id="kanda-edition-shell-css">{css}</style>'


def inline_shell_js_tag() -> str:
    js = SHELL_JS_PATH.read_text(encoding="utf-8")
    return f'<script id="kanda-edition-shell-js">{js}</script>'


def extract_edition_num(html_text: str) -> str | None:
    m = re.search(r"(?:Edi(?:ç|&ccedil;)ão|Edition)\s+(\d+)", html_text)
    if m:
        return m.group(1)
    m2 = re.search(r"ISSUE\s*#?\s*(\d+)", html_text, re.I)
    if m2:
        return m2.group(1)
    return None


def edition_ambient_html(edition_num: str | None = None) -> str:
    label = f"ED. {html.escape(str(edition_num), quote=True)} · RISO PRINT" if edition_num else "KANDA IA · RISO PRINT"
    return (
        '<div class="riso-ambient" aria-hidden="true">'
        '<span class="riso-blob riso-blob-l"></span>'
        '<span class="riso-blob riso-blob-r"></span>'
        '<span class="riso-ring"></span>'
        '<span class="riso-ghost">IA</span>'
        '<span class="riso-crop rc-tl"></span>'
        '<span class="riso-crop rc-tr"></span>'
        '<span class="riso-crop rc-bl"></span>'
        '<span class="riso-crop rc-br"></span>'
        '<div class="riso-rail riso-rail-l">'
        '<div class="riso-swatches"><i></i><i></i><i></i><i></i></div>'
        '<span class="riso-vtext">LUANDA · #KANDAIA</span>'
        '</div>'
        '<div class="riso-rail riso-rail-r">'
        f'<span class="riso-vtext">{label}</span>'
        '<div class="riso-ticks"></div>'
        '</div>'
        '</div>'
    )


def _nav_label(pt: str, en: str, mode: str) -> str:
    if mode == "en-only":
        return en
    if mode == "pt-only":
        return pt
    return f'<span lang="pt">{pt}</span><span lang="en">{en}</span>'


def edition_header_html(mode: str = "bi", lang: str = "pt", wx_html: str = "") -> str:
    """Return the unified sticky 5-tab Riso site header for newsletter editions."""
    links = []
    for href, pt, en, is_current in NAV_ITEMS:
        cur = ' aria-current="page"' if is_current else ""
        links.append(f'<a href="{href}"{cur}>{_nav_label(pt, en, mode)}</a>')
    nav_aria = "Main navigation" if (mode == "en-only" or lang == "en") else "Navegação principal"

    lang_html = ""
    if mode == "bi":
        pt_pressed = "false" if lang == "en" else "true"
        en_pressed = "true" if lang == "en" else "false"
        lang_aria = "Language" if lang == "en" else "Idioma"
        lang_html = (
            f'<div class="lang" role="group" aria-label="{lang_aria}">'
            f'<button type="button" data-l="pt" aria-pressed="{pt_pressed}">PT</button>'
            f'<button type="button" data-l="en" aria-pressed="{en_pressed}">EN</button>'
            '</div>'
        )

    return (
        '<header class="top kanda-site-top">'
        f'{wx_html}'
        '<div class="wrap"><div class="bar">'
        f'<a class="logo" href="https://kandaia.ao/" aria-label="Kanda IA">{_LOGO_SVG}<span>Kanda <b>IA</b></span></a>'
        f'<nav class="nav" aria-label="{nav_aria}">{"".join(links)}</nav>'
        f'{lang_html}'
        '</div></div></header>'
    )
