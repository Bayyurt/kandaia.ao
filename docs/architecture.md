# Kanda IA · architecture

Public overview of how the Kanda IA website and its signup backend fit together. No private configuration lives in this file or this repository.

## Pieces

| Piece | Where | What it does |
|---|---|---|
| Website | `Bayyurt/kandaia.ao` (public) → GitHub Pages, https://kandaia.ao/ | Static HTML/CSS/JS, served from the repo root on `main` |
| Previews | `Bayyurt/kanda-preview` (public) → https://bayyurt.github.io/kanda-preview/ | `noindex` review copies shown to the owner before publishing |
| Signup API | `https://kanda-api.pages.dev` (Cloudflare Pages + D1) | Stores newsletter signups and unlocks the LCS26 deck |

DNS for `kandaia.ao` is managed on Cloudflare and points the site to GitHub Pages.

## Website pages

| Path | Content |
|---|---|
| `/` | Home: entry page linking to the learning spaces, community and newsletter |
| `/aprender/` | Guide directory |
| `/aprender/aprender-com-ia/`, `/aprender/escrever-melhor/`, `/aprender/verificar-respostas/` | Beginner guides, PT + EN |
| `/experimentar/` | Local prompt-building exercise (a text template, not live AI; nothing is sent) |
| `/comunidade/` | Community, Instagram, sessions. `#sessoes`: LCS26 presentation unlock by email |
| `/solucoes/` | Business enquiries |
| `/ig/` | Landing page for Instagram visitors, with an inline signup form |
| `/newsletter/` | Archive of the AI Newsletter by Kanda IA |
| `/newsletter/YYYY-MM-DD/` and `/newsletter/YYYY-MM-DD/en/` | One edition per date |
| `/brief/` | Old edition addresses, kept so old links still work |

Shared files in `/assets/`:
- `site.css`: Riso Mainframe styles, embedded fonts.
- `site.js`: PT | EN switch (preference saved in `localStorage`), prompt builder.
- `kanda-avatar.js`: living three-ink logo.
- `signup.js`: signup pop-up that comes out of the avatar.
- `signup-capture.js`: shared sender for inline signup forms.

## Preview workflow

1. Build the change on a branch.
2. For review, copy the page into `Bayyurt/kanda-preview` under a folder such as `nl/YYYY-MM-DD/`, with `<meta name="robots" content="noindex">`. That repo's `robots.txt` disallows all crawlers.
3. Preview pages must not create real signups: the signup scripts carry a preview flag.
4. After the owner's OK, copy the approved files into `Bayyurt/kandaia.ao`, remove `noindex`, and merge to `main`.

## Signup API · public contract

Base URL: `https://kanda-api.pages.dev`. Requests from the browser are accepted from `https://kandaia.ao`, `https://www.kandaia.ao`, `https://bayyurt.github.io` and local development origins. Other origins get `403`.

### `POST /api/signup` (also accepts `POST /` and `POST /signup`)

Body: JSON (as sent by the site) or form data.

```json
{ "email": "nome@email.com", "nome": "Nome", "pagina": "/ig/", "origem": "ig", "_honey": "" }
```

- `email` is required and validated. `nome`, `pagina` and `origem` are optional.
- `_honey` is a hidden anti-bot field: leave it empty.
- Success: `200` `{ "success": true, "ok": true }`. A repeat email updates the existing record.
- Errors: `400` `{ "success": false, "error": "email" }` or `"bad body"`; `403` `"origin"`; `500` `"store"`.

### `POST /api/unlock/lcs26`

Body: `{ "email": "nome@email.com", "_honey": "" }`. Records the email and returns short-lived download links:

```json
{ "success": true, "expires": 1798000000, "links": { "pdf": "https://kanda-api.pages.dev/api/download/lcs26/pdf?...", "html": "https://kanda-api.pages.dev/api/download/lcs26/html?..." } }
```

### `GET /api/download/lcs26/{pdf|html}`

Serves the file only through a valid, unexpired link returned by the unlock call. Direct requests to the stored files return `404`.

### `GET /health`

`200` `{ "ok": true }`.

There is also a protected export endpoint for the owner. Its credentials are never stored in this repository.

## Rules

- All signup forms and the pop-up use `https://kanda-api.pages.dev/api/signup`. Never FormSubmit or another email-based form service.
- Never put credentials, private configuration IDs, database exports or subscriber data in this repository.
