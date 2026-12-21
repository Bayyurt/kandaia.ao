# Newsletter Production Toolkit (`scripts/newsletter/`)

Reusable scripts to produce **AI Newsletter by Kanda IA** editions in **Riso Mainframe** style (web PT + EN, static HTML email, and WhatsApp broadcast text).

> **No secrets here:** This directory is public. Never store API keys, D1 tokens, or SMTP/webmail credentials here.

## Pipeline

1. **Capture source snips** (optional, requires Playwright from `requirements-dev.txt`):
   ```sh
   python scripts/newsletter/snip_sources.py path/to/edition.json --out path/to/snips
   ```
   Saves `01.jpg`, `02.jpg`, ... (`600×360`) from each story's `url`. Reference them via `"snip_path"` in the JSON.

2. **Build the edition** (Python 3 stdlib only, extracts Riso CSS/SVGs/scripts from `newsletter/2026-12-18/index.html`):
   - **Preview build** (`noindex`, omits `signup.js`, targets `Bayyurt/kanda-preview`):
     ```sh
     python scripts/newsletter/build_edition.py path/to/edition.json --out path/to/preview/nl/YYYY-MM-DD --preview
     ```
   - **Live build** (for `kandaia.ao/newsletter/YYYY-MM-DD/` after owner's explicit OK):
     ```sh
     python scripts/newsletter/build_edition.py path/to/edition.json --out newsletter/YYYY-MM-DD
     ```
   Outputs: `index.html` (PT), `en/index.html` (EN), `email.html` (static, no JS), `whatsapp-pt.txt`, `whatsapp-en.txt`, and `kanda-still.png`.

3. **Run QA & optional screenshots**:
   ```sh
   python scripts/newsletter/qa_edition.py path/to/output --preview
   # Add --screenshots path/to/shots for 390x844 and 1280x800 PT/EN PNGs
   ```

4. **Send email (after owner's explicit OK)**:
   Reads `KANDA_SMTP_HOST`, `KANDA_SMTP_PORT`, `KANDA_SMTP_USER`, and `KANDA_SMTP_PASS` from `../.env` (outside the repo, never committed). Dry-run by default:
   ```sh
   python scripts/newsletter/send_email.py path/to/email.html --subject "AI Newsletter by Kanda IA · 23 dez 2026" --to "nome@email.com" --name "Nome"
   # Add --live only after confirming the dry-run output
   ```

## Smoke test

```sh
python scripts/newsletter/build_edition.py scripts/newsletter/example_edition.json --out /tmp/nl_smoke --preview
python scripts/newsletter/qa_edition.py /tmp/nl_smoke --preview
```
