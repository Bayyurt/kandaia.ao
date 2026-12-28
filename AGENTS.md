# AGENTS.md · Kanda IA

Instructions for any coding agent working on this repository (Codex, Antigravity, Cursor, Claude Code, and others).
**This repository is public.** Never add personal contact details, credentials, private IDs, subscriber data, or internal notes to any file here.

## 1. What Kanda IA is

- **Kanda IA** (`kandaia.ao`) is an Angola-wide AI community: it helps people in Angola learn, try and share AI.
- Brand hashtag: **#KandaIA**. **No tagline.**
- Public contact: `info@kandaia.ao` · Instagram: `@kandaia.ao` (https://www.instagram.com/kandaia.ao/) · LinkedIn: https://www.linkedin.com/company/kandaia/.
- Main content: the site, the **AI Newsletter by Kanda IA** (Monday, Wednesday, Friday), Instagram, and LinkedIn.

## 2. Visual identity: Riso Mainframe

Riso print look on cream paper. Keep it on every page. Do not go back to the old purple/neon look, and do not redesign without the owner's explicit approval.

| Role | Colour |
|---|---|
| Paper / background | cream `#f4eedf` (site variants `#f4efe4`, `#f5efe1`) |
| Text | navy `#12204a` |
| Blue ink | `#0078bf` (dark blue `#005b93`) |
| Yellow ink | `#ffe800` |
| Pink ink | `#ff48b0` |

- **Typography:** condensed display face for headlines, sans for body, mono for labels/UI. On the site these are embedded as `Kanda Cond`, `Kanda Sans`, `Kanda Mono` (data URIs in the CSS, no remote fonts).
- **Logo:** the three-ink knot (yellow, pink, blue).
  - **Website:** the *living* avatar, `assets/kanda-avatar.js`: small, unframed, top-right, draggable; dragging cuts a thin slash with code rain that heals; it wanders and returns. Light on phones, off when the visitor prefers reduced motion.
  - **Email:** a *static* still of the logo (`kanda-still.png` in each edition). No animation, no scripts.
  - **Instagram / LinkedIn / socials:** the static Riso three-ink logo on cream.
- The signup pop-up comes out of the Kanda avatar (`assets/signup.js`).
- One accent colour and one idea per visual. Use real screenshots ("snips") of news sources, never mock-ups.
- Details: `.agents/skills/kanda-riso-style/SKILL.md`.

## 3. Copy and language

- **Portuguese by default**, European/Angolan Portuguese, Luanda spoken voice: short, direct, confident sentences, one idea per line, no filler, no pompous or institutional wording.
- Bilingual **PT | EN** with a language switch at the top. **Each version is fully in one language**, never mixed.
- Never use the phrases **"na prática"** or **"em português claro"**. No language tags like "em português".
- **No internal process notes** on any public surface (page, email, WhatsApp text, preview): no status blocks, sourcing method, story caps, engagement numbers, translation or verification disclaimers.
- Never invent data, prices, dates, events or results.
- **Privacy:** keep the founder's personal name, personal email, phone numbers and personal handles off the site. Public contact is `info@kandaia.ao`. Exception: credit for the Luanda Creative Summit 2026 (LCS26) session coverage, where the speakers are named as published. Never list subscriber emails or phone numbers.

## 4. Architecture and conventions

- Pure static **HTML/CSS/JS** served by **GitHub Pages from the repository root on `main`** → https://kandaia.ao/. No build step, no framework. `.nojekyll` is present.
- Shared assets: `assets/site.css`, `assets/site.js` (PT/EN switch), `assets/kanda-avatar.js`, `assets/signup.js` (pop-up), `assets/signup-capture.js` (inline forms).
- **Signup forms and the pop-up post to `https://kanda-api.pages.dev/api/signup`** (Cloudflare + D1). **Never use FormSubmit** or any email-based form service.
- Preview pages must not send real signups (`PREVIEW` flag in the signup scripts).
- New content needs both PT and EN text. Keep navigation, footer, titles, descriptions, canonical and social metadata consistent; update `sitemap.xml` when adding pages.
- No analytics, ads, cookies, remote fonts or JS libraries.
- Map of pages and the API contract: `docs/architecture.md`.

Repository map:

```
/                     home
/aprender/            guide directory + 3 beginner guides
/experimentar/        local prompt-building exercise
/comunidade/          community, sessions (LCS26 deck unlock at #sessoes)
/solucoes/            business enquiries
/ig/                  Instagram landing with inline signup
/newsletter/          AI Newsletter archive; editions at /newsletter/YYYY-MM-DD/ (+ /en/)
/brief/               old edition URLs kept for redirects
/assets/              shared CSS, JS, images
/tests/               Python checks (some are outdated, see docs/local-workflow.md)
```

## 5. Preview and QA

1. Work on a branch, never directly on `main`.
2. Preview locally: `python3 -m http.server 8000` → http://localhost:8000/
3. Or publish a **`noindex`** preview to the separate repo `Bayyurt/kanda-preview` (https://bayyurt.github.io/kanda-preview/), e.g. `nl/YYYY-MM-DD/`. The owner prefers preview links over HTML or PDF files.
4. Check **phone (390×844)** and **desktop (1280×800)**, in PT and EN. Show both screenshots to the owner before anything goes live.
5. **Nothing goes live without the owner's explicit OK.** Newsletter pages are published and emailed only after that OK.
6. After merging to `main`, wait for the Pages deploy and check that every changed URL returns **HTTP 200** and matches the local files.

Step by step: `docs/local-workflow.md`.

## 6. Working alongside other harnesses

- `git pull` before you start editing; several agents may work on this repo.
- One task per branch. Keep commits small and messages clear.
- Never commit `.env` files, credentials, database exports, mailbox backups, subscriber lists or local screenshots.
- Do not rewrite history or force-push `main`.
- Leave unrelated files alone; do not "clean up" old editions.
