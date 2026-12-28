# Newsletter Production Toolkit (`scripts/newsletter/`)

Reusable scripts to produce **AI Newsletter by Kanda IA** editions in **Riso Mainframe** style (web PT + EN, static HTML email, and WhatsApp broadcast text).

> **No secrets here:** This directory is public. Never store API keys, D1 tokens, or SMTP/webmail credentials here.

## Pipeline

1. **Fetch editorial images** (HTTP `og:image`/editorial + Playwright fallback from `requirements-dev.txt`, shared with `build_ig_pack.py`):
   ```sh
   python scripts/newsletter/snip_sources.py ../kanda-preview/nl/YYYY-MM-DD/edition.json --out ../kanda-preview/nl/YYYY-MM-DD/snips
   ```
   Saves uncropped `01.jpg`, `02.jpg`, ... (max width `720px`, natural aspect ratio preserved) from each story's `url`. Store `edition.json` and `snips/` inside `../kanda-preview/nl/YYYY-MM-DD/` and reference images with relative paths (e.g. `"snip_path": "snips/01.jpg"`, no absolute paths or private data) so any fresh Remote conversation can promote without local `/tmp` state.

2. **Build the edition** (Python 3 stdlib only, extracts Riso CSS/SVGs/scripts from `newsletter/2026-12-18/index.html`):
   - **Preview build** (`noindex`, omits `signup.js`, targets `Bayyurt/kanda-preview`):
     ```sh
     python scripts/newsletter/build_edition.py ../kanda-preview/nl/YYYY-MM-DD/edition.json --out ../kanda-preview/nl/YYYY-MM-DD --preview
     ```
     `--preview` also writes a portable `edition.json` and relative `snips/` into the preview directory automatically (even when the input draft was in `/tmp`).
   - **Live build** (for `kandaia.ao/newsletter/YYYY-MM-DD/` after owner's explicit OK):
     ```sh
     python scripts/newsletter/build_edition.py ../kanda-preview/nl/YYYY-MM-DD/edition.json --out newsletter/YYYY-MM-DD
     ```
   Outputs: `index.html` (PT), `en/index.html` (EN), `email.html` (static, no JS), `whatsapp-pt.txt`, `whatsapp-en.txt`, and `kanda-still.png`.
   Both web pages get SEO tags in `<head>`: a `<title>` with the lead story (story 01), the date and `Kanda IA` (Portuguese date on PT, English on EN), a meta description from the edition TL;DR, `og:title`/`og:description`, and Article JSON-LD naming Kanda IA. `qa_edition.py` checks these tags. `promote_edition.py` keeps `/ig/` in `sitemap.xml` when it adds the new edition.

3. **Run QA & optional screenshots**:
   ```sh
   python scripts/newsletter/qa_edition.py path/to/output --preview
   # Add --screenshots path/to/shots for 390x844 and 1280x800 PT/EN PNGs
   ```

4. **Send email (after owner's explicit OK)**:
   Reads `RESEND_API_KEY` (recommended, HTTPS port 443) or `KANDA_SMTP_*` fallback from `../.env` (outside the repo, never committed). Pulls active subscribers directly from Cloudflare D1 (`kanda-signups`) via Cloudflare REST API (`CLOUDFLARE_API_TOKEN` + `CLOUDFLARE_ACCOUNT_ID`, ideal for Remote Agents / cloud) or local `wrangler` auth fallback, tracks SHA-256 deduplication hashes in D1 (`newsletter_sends` via `--edition`) and/or `--state`, and runs in dry-run mode by default:
   ```sh
   python scripts/newsletter/send_email.py newsletter/YYYY-MM-DD/email.html --subject "AI Newsletter by Kanda IA · 22 dez 2026" --d1 --edition YYYY-MM-DD
   # Add --live only after confirming the dry-run output
   ```

5. **Promote a reviewed edition to live `kandaia.ao` (after owner's explicit OK)**:
   Builds live HTML/email/WhatsApp/cover.webp, runs `qa_edition.py`, and updates `newsletter/index.html`, `index.html`, `ig/index.html`, and `sitemap.xml` in one command:
   ```sh
   python scripts/newsletter/promote_edition.py ../kanda-preview/nl/YYYY-MM-DD/edition.json
   ```

6. **Generate Instagram pack (10 Stories + 12-slide Carousel + caption in PT-AO):**
   Accepts either `edition.json` or a built `newsletter/YYYY-MM-DD/index.html` (automatically falling back to embedded editorial images in the HTML if needed). Automatically fetches real article images via HTTP with Playwright fallback and caches them in `<out>/media/` (use `--refresh-media` to re-download or `--no-fetch` to skip network fetching). Rotates 4 balanced Riso layouts (`GAZETA`, `CARTAZ`, `BLUEPRINT`, `FRONTPAGE` with zero back-to-back repeats) across both Carousel story slides and Stories, keeps the Carousel top-right corner clear of Instagram's `X/12` and Story-reshare badges, fills the Story/Carousel safe zones, and supports optional per-story `ig_layout` (`gazeta`, `cartaz`, `blueprint`, `frontpage`) and `ig_stat_pt` (`"VAL|LABEL"` or list of up to 2) plus edition-level `ig_caption_pt`, `ig_hook_pt`, and `ig_also_pt` fields in `edition.json`:
   ```sh
   python scripts/newsletter/build_ig_pack.py newsletter/YYYY-MM-DD/index.html --out ../ig-packs/YYYY-MM-DD
   ```
   Outputs: `carousel/slide-01-cover.png` … `slide-12-cta.png` (`1080×1350`), `stories/story-01.png` … `story-10.png` (`1080×1920`), `media/`, `caption.txt`, and `preview.html` (with an Instagram safe-zone overlay toggle and caption fold preview; keep rendered packs outside Git).

7. **Publish or draft to Instagram via Buffer GraphQL API (after owner's explicit OK):**
   Reads `BUFFER_API_KEY` from `../.env` (never committed). Dry-run by default:
   ```sh
   python scripts/newsletter/publish_ig.py --check
   python scripts/newsletter/publish_ig.py ../kanda-preview/ig/YYYY-MM-DD
   # Use --mode draft to upload drafts to Buffer, or --mode queue / --mode now after explicit OK
   ```

8. **Generate LinkedIn PDF carousel pack (12-slide PDF + slides + contact sheet + PT-AO copy):**
   Accepts either `edition.json` (using `snip_path` automatically as fallback if full-res fetch fails or `--no-fetch` is set) or a built `newsletter/YYYY-MM-DD/index.html`. Reuses the same 4-layout Riso carousel rotation with LinkedIn branding (`linkedin.com/company/kandaia · kandaia.ao` footers, `kandaia.ao/newsletter` CTA, no "link na bio"). Supports optional edition-level `li_caption_pt`, `li_hook_pt`, `li_also_pt`, `li_doc_title_pt`, and `li_first_comment_pt` fields in `edition.json`. Media cache defaults to the system temp dir (never written inside `--out`):
   ```sh
   python scripts/newsletter/build_linkedin_pack.py ../kanda-preview/nl/YYYY-MM-DD/edition.json --out ../kanda-preview/li/YYYY-MM-DD
   ```
   Outputs: `slides/slide-01-cover.png` … `slide-12-cta.png` (`1080×1350`), `kanda-newsletter-YYYY-MM-DD-edN.pdf`, `contact-sheet.png`, `caption.txt`, `meta.json`, `preview.html`, and `index.html` (`noindex` swipeable viewer).

9. **Publish or draft to LinkedIn Company Page via Buffer GraphQL + Tus API (after owner's explicit OK):**
   Reads `BUFFER_API_KEY` from environment or `../.env`. Dry-run by default:
   ```sh
   python scripts/newsletter/publish_linkedin.py --check
   python scripts/newsletter/publish_linkedin.py ../kanda-preview/li/YYYY-MM-DD
   # Use --mode draft to save a draft in Buffer, or --mode queue / --mode now after explicit OK
   ```

## Smoke test

```sh
python scripts/newsletter/build_edition.py scripts/newsletter/example_edition.json --out /tmp/nl_smoke --preview
python scripts/newsletter/qa_edition.py /tmp/nl_smoke --preview
```
