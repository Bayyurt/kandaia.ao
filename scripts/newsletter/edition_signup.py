"""Inline newsletter signup block for edition pages (shared by build_edition.py and patch_editions.py).

The block reuses the homepage inline form contract: form[data-kanda-inline-signup], handled by the
inline-signup logic in assets/signup-capture.js. Without JavaScript the form posts (method=post) to
the signup API, which redirects to /subscricao/obrigado/ or /subscricao/erro/.
Styles are self-contained so the block looks the same on every edition, including older layouts.
"""

from __future__ import annotations

API_ACTION = "https://kanda-api.pages.dev/api/signup"
CAPTURE_SCRIPT = '<script src="/assets/signup-capture.js?v=3" defer></script>'
MARKER = 'id="subscrever"'

STYLE = (
    '<style id="kanda-ed-signup-css">'
    '.kanda-ed-signup{box-sizing:border-box;max-width:780px;margin:40px auto 36px;padding:0 24px;'
    'font-family:KInter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#12204a;text-align:left;line-height:1.5}'
    '.kanda-ed-signup *{box-sizing:border-box}'
    '.kanda-ed-signup .kanda-ed-card{background:#fffaf0;border:2px solid #12204a;box-shadow:6px 6px 0 rgba(255,72,176,.85),-3px -3px 0 rgba(255,232,0,.9);padding:24px}'
    '.kanda-ed-signup .kanda-ed-kicker{display:inline-block;margin:0 0 10px;padding:3px 8px;background:#ffe800;border:2px solid #12204a;'
    'font:700 12px/1.2 KMono,ui-monospace,Menlo,Consolas,monospace;letter-spacing:.06em;text-transform:uppercase;color:#12204a}'
    '.kanda-ed-signup h2{margin:0 0 8px;font:700 clamp(26px,4vw,34px)/1.05 KCond,"Arial Narrow","Roboto Condensed",Impact,sans-serif;color:#005b93;letter-spacing:0;text-transform:none}'
    '.kanda-ed-signup p{margin:0 0 14px;color:#33406a;font-size:16px}'
    '.kanda-ed-signup label.kanda-ed-lbl{display:block;margin:0 0 6px;font:700 12px/1.2 KMono,ui-monospace,Menlo,Consolas,monospace;letter-spacing:.06em;text-transform:uppercase;color:#005b93}'
    '.kanda-ed-signup .kanda-ed-row{display:flex;flex-wrap:wrap;gap:10px}'
    '.kanda-ed-signup input[type=email]{flex:1 1 220px;min-width:0;min-height:48px;padding:0 12px;font:400 16px KInter,system-ui,sans-serif;'
    'border:2px solid #12204a;border-radius:0;background:#f5efe1;color:#12204a}'
    '.kanda-ed-signup input[type=email]:focus{outline:3px solid #0078bf;outline-offset:1px}'
    '.kanda-ed-signup input[aria-invalid=true]{border-color:#b3126b}'
    '.kanda-ed-signup button[type=submit]{flex:0 0 auto;min-height:48px;padding:12px 20px;cursor:pointer;font:800 15px/1 KCond,"Kanda Cond","Arial Narrow",Impact,sans-serif;'
    'letter-spacing:.045em;text-transform:uppercase;color:#12204a;background:#ffe800;border:2px solid #09122e;border-radius:0;box-shadow:3px 3px 0 #ff48b0;transform:rotate(-0.5deg);transition:transform .2s cubic-bezier(.22,1.5,.36,1),box-shadow .2s cubic-bezier(.22,1.5,.36,1),filter .14s ease}'
    '.kanda-ed-signup button[type=submit]:hover,.kanda-ed-signup button[type=submit]:focus-visible{transform:translate(-2px,-3px) rotate(0deg) scale(1.03);box-shadow:5px 5px 0 #0078bf;filter:brightness(1.04)}'
    '.kanda-ed-signup button[type=submit]:active{transform:translate(1px,1px) rotate(0deg) scale(.98);box-shadow:1px 1px 0 #12204a}'
    '.kanda-ed-signup button[type=submit]:disabled{opacity:.6;cursor:wait;transform:none}'
    '.kanda-ed-signup .nl-msg{margin:8px 0 0;font-size:15px;font-weight:600;color:#a3125f;min-height:1.2em}'
    '.kanda-ed-signup .nl-msg:empty{display:none}'
    '.kanda-ed-signup .nl-done p{margin:0 0 6px;color:#12204a}'
    '.kanda-ed-signup .nl-done-h{font:700 24px/1.1 KCond,"Arial Narrow",Impact,sans-serif;color:#005b93}'
    '.kanda-ed-signup .kanda-ed-hp{position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden}'
    '.kanda-ed-signup .nl-form-wrap{position:relative}'
    '.kanda-ed-topbar{width:100%;box-sizing:border-box;max-width:780px;margin:12px auto 0;padding:0 24px;text-align:right}.kanda-ed-topbar .kanda-ed-toplink{margin:0}@media(max-width:760px){.kanda-ed-topbar{padding:0 74px 0 16px}}.kanda-ed-toplink{display:inline-flex;align-items:center;gap:6px;margin:4px 8px;padding:8px 14px;min-height:36px;background:#ffe800;color:#12204a!important;border:2px solid #09122e;border-radius:0;box-shadow:3px 3px 0 #ff48b0;text-decoration:none;font:800 14px/1 KCond,"Kanda Cond","Arial Narrow",Impact,sans-serif;text-transform:uppercase;letter-spacing:.045em;transform:rotate(-0.6deg);transition:transform .2s cubic-bezier(.22,1.5,.36,1),box-shadow .2s cubic-bezier(.22,1.5,.36,1),filter .14s ease}.kanda-ed-toplink:hover,.kanda-ed-toplink:focus-visible{transform:translate(-2px,-3px) rotate(0deg) scale(1.04);box-shadow:5px 5px 0 #0078bf;filter:brightness(1.04)}.kanda-ed-toplink:active{transform:translate(1px,1px) rotate(0deg) scale(.98);box-shadow:1px 1px 0 #12204a}'
    '@media(max-width:560px){.kanda-ed-signup{padding:0 16px}.kanda-ed-signup .kanda-ed-card{padding:18px}.kanda-ed-signup button[type=submit]{width:100%}}'
    '</style>'
)


def _bi(pt: str, en: str, mode: str) -> str:
    if mode == "en-only":
        return en
    if mode == "pt-only":
        return pt
    return f'<span lang="pt">{pt}</span><span lang="en">{en}</span>'


def signup_block(page_path: str, mode: str = "bi", preview: bool = False) -> str:
    """Return the signup section markup.

    mode: "bi" (PT/EN spans switched by the page), "en-only" or "pt-only" for single-language pages.
    preview: preview builds never post anywhere (no action; the builder omits the signup scripts).
    """
    action = "" if preview else f' action="{API_ACTION}"'
    lang_value = "en" if mode == "en-only" else "pt"
    placeholder = "name@email.com" if mode == "en-only" else "nome@email.com"
    return (
        f'<section class="kanda-ed-signup" id="subscrever" aria-labelledby="kanda-ed-signup-t">{STYLE}'
        '<div class="kanda-ed-card"><div class="nl-form-wrap">'
        '<p class="kanda-ed-kicker">AI Newsletter by Kanda IA</p>'
        f'<h2 id="kanda-ed-signup-t">{_bi("Recebe a newsletter por email.", "Get the newsletter by email.", mode)}</h2>'
        f'<p>{_bi("Segunda, quarta e sexta: o essencial da IA em Angola, África e no mundo. Grátis.", "Monday, Wednesday and Friday: the essentials of AI in Angola, Africa and the world. Free.", mode)}</p>'
        f'<form data-kanda-inline-signup data-origem="newsletter-edition" method="post"{action} novalidate>'
        '<label class="kanda-ed-lbl" for="nl-email-edition">Email</label>'
        '<div class="kanda-ed-row">'
        f'<input id="nl-email-edition" name="email" type="email" autocomplete="email" inputmode="email" autocapitalize="off" spellcheck="false" required maxlength="120" placeholder="{placeholder}">'
        f'<button type="submit">{_bi("Subscrever", "Subscribe", mode)}</button>'
        '</div>'
        f'<input type="hidden" name="pagina" value="{page_path}">'
        '<input type="hidden" name="origem" value="newsletter-edition">'
        f'<input type="hidden" name="lang" value="{lang_value}" data-kanda-lang>'
        f'<div class="kanda-ed-hp" aria-hidden="true"><label>{_bi("Não preencher", "Leave blank", mode)}<input name="_honey" tabindex="-1" autocomplete="off"></label></div>'
        '<p class="nl-msg" role="status" aria-live="polite"></p>'
        '</form>'
        '<div class="nl-done" hidden role="status" aria-live="polite">'
        f'<p class="nl-done-h">{_bi("Feito. Estás na lista.", "Done. You are on the list.", mode)}</p>'
        f'<p>{_bi("Vais receber a próxima edição por email.", "You will get the next edition by email.", mode)}</p>'
        '</div>'
        '</div></div></section>'
    )


def top_link(mode: str = "bi") -> str:
    """Small subscribe link shown just under the edition header (outside the header, so the logo never covers it)."""
    return ('<div class="kanda-ed-topbar">'
            f'<a class="kanda-ed-toplink" href="#subscrever">{_bi("Subscrever", "Subscribe", mode)}</a>'
            '</div>')
