# Kanda IA

Bilingual (**PT-AO | EN**) static website for **Kanda IA**, an Angola-wide AI community helping people learn, experiment and share AI. Published from `main` via GitHub Pages (`.nojekyll`, no build step, no framework) at https://kandaia.ao/.

## Structure

| Route | Content |
|---|---|
| `/` | Entry page with featured guide and links to learning spaces, community and newsletter |
| `/aprender/` | Guide directory + three beginner guides (`/aprender/aprender-com-ia/`, `/aprender/escrever-melhor/`, `/aprender/verificar-respostas/`) |
| `/experimentar/` | Local prompt-building exercise (text template only, not live AI; nothing is saved or transmitted) |
| `/comunidade/` | Community, Instagram, participation guidance and LCS26 session coverage (`#sessoes` email-gated PDF/HTML deck unlock) |
| `/solucoes/` | Separate, secondary business enquiries |
| `/ig/` | Instagram landing page with inline signup |
| `/newsletter/` | **AI Newsletter by Kanda IA** archive and editions at `/newsletter/YYYY-MM-DD/` (+ `/en/`) |
| `/brief/` | Legacy edition redirect stubs kept so old links continue to work |

Navigation opens real pages without a JavaScript router; direct links and reloads work across all routes.

## Visual identity: Riso Mainframe

Every page uses the **Riso Mainframe** print aesthetic on cream paper (`#f4eedf` / `#f4efe4` / `#f5efe1`), navy text (`#12204a`), and three ink accents: blue (`#0078bf`), yellow (`#ffe800`), and pink (`#ff48b0`).

- **Typography:** embedded `Kanda Cond`, `Kanda Sans`, and `Kanda Mono` (`data:font/woff2` in `assets/site.css`, no remote fonts).
- **Logo:** three-ink knot — living draggable avatar on the web (`assets/kanda-avatar.js`), static `kanda-still.png` in emails and socials.
- **Privacy & footprint:** no analytics, ads, cookies, remote fonts, or external JS libraries. Only language preference (`kanda-lang`) and popup state are stored in `localStorage`.

## Shared scripts & signup backend

- `assets/site.js` — PT-AO / EN language switch, local prompt builder on `/experimentar/`, and ambient Luanda weather strip (Open-Meteo).
- `assets/kanda-avatar.js` — living three-ink knot avatar.
- `assets/signup.js` — shadow-DOM newsletter signup pop-up triggered from the avatar.
- `assets/signup-capture.js` — shared sender for inline signup forms.

All signup forms and the pop-up post to Cloudflare Pages + D1 (`https://kanda-api.pages.dev/api/signup`; LCS26 unlock via `/api/unlock/lcs26`). Never use FormSubmit or email-based form services.

## Docs & agent setup

- [AGENTS.md](AGENTS.md) — brand, copy, privacy, preview and deployment rules for any coding agent
- [CLAUDE.md](CLAUDE.md) — entrypoint pointing to `AGENTS.md` and `.agents/skills/`
- [docs/architecture.md](docs/architecture.md) — pages, `Bayyurt/kanda-preview` workflow, and public API contract
- [docs/local-workflow.md](docs/local-workflow.md) — branching, local preview, QA screenshots, and deployment checklist
- `.agents/skills/` — portable skills (`kanda-riso-style`, `kanda-newsletter-producao`)

## Local preview & tests

Preview locally from the repository root:

```sh
python -m http.server 8000
```

Run standard-library unit tests and JS syntax checks:

```sh
python -m unittest discover -s tests -v
node --check assets/site.js
node --check assets/signup.js
node --check assets/signup-capture.js
node --check assets/kanda-avatar.js
```

Optional Playwright browser suite (isolated Chromium, not a personal browser profile):

```sh
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python tests/browser_check.py
```

## Contact & brand

- Website: https://kandaia.ao/
- Email: `info@kandaia.ao`
- Instagram: https://www.instagram.com/kandaia.ao/ (`@kandaia.ao`)
- Brand hashtag: `#KandaIA` (no tagline)
