# Kanda IA · local workflow

How to work on the site from any coding harness (Antigravity, Codex, Cursor, and others) and deploy safely.
Use a personal computer, not a work machine.

## 1. Clone

```sh
git clone https://github.com/Bayyurt/kandaia.ao.git
cd kandaia.ao
git pull
git checkout -b feature/short-description
```

Open the folder in your harness. It reads `AGENTS.md` automatically (Claude Code: `CLAUDE.md` points to it).

Requirements: Git, Python 3, and optionally Node.js for `node --check`. No build step and no package install are needed to view the site.

## 2. Run a local preview

```sh
python3 -m http.server 8000
```

Open http://localhost:8000/ . Use the PT | EN switch and visit each page you changed.

Note: a local test signup is accepted by the API from `localhost`, so it creates a real record. Prefer checking forms on a preview page, or use an address you control and tell the owner.

## 3. Checks

```sh
node --check assets/site.js
node --check assets/signup.js
python3 -m unittest discover -s tests -v
```

The Python suite is partly outdated and already reports failures on `main`. Run it before and after your change and make sure you did not add new failures.

Optional browser suite (Playwright):

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python tests/browser_check.py
```

## 4. Phone and desktop screenshots

With Playwright (from the virtual environment above), for each changed page and both languages:

```sh
.venv/bin/python - <<'PY'
from playwright.sync_api import sync_playwright
pages = ["/"]                      # pages you changed
sizes = {"phone": (390, 844), "desktop": (1280, 800)}
with sync_playwright() as p:
    b = p.chromium.launch()
    for path in pages:
        for name, (w, h) in sizes.items():
            pg = b.new_page(viewport={"width": w, "height": h})
            pg.goto("http://localhost:8000" + path)
            pg.wait_for_timeout(1500)
            slug = path.strip("/").replace("/", "-") or "home"
            pg.screenshot(path=f"screenshots/{slug}-{name}.png", full_page=True)
    b.close()
PY
```

`screenshots/` is ignored by git. You can also use your browser's device toolbar at 390×844 and 1280×800.

Check: Riso Mainframe look intact, no sideways scroll on phone, PT and EN not mixed, living avatar visible top-right, no internal notes, no personal contact details.

## 5. Share a preview

Option A: send the screenshots.
Option B: push a `noindex` copy to `Bayyurt/kanda-preview` (for example `nl/YYYY-MM-DD/`) and share https://bayyurt.github.io/kanda-preview/nl/YYYY-MM-DD/ once it returns 200.

## 6. Deploy safely

1. Push your branch and open a pull request into `main`.
2. Wait for the owner's explicit OK.
3. Merge. GitHub Pages deploys `main` automatically, usually within a few minutes.
4. Verify:

```sh
curl -s -o /dev/null -w "%{http_code}\n" https://kandaia.ao/
curl -s -o /dev/null -w "%{http_code}\n" https://kanda-api.pages.dev/health
```

Every changed URL must return `200`. Compare the live HTML with your local file, then take live phone and desktop screenshots.

## 7. Working with other harnesses at the same time

- `git pull` before starting and before pushing.
- One branch per task; do not edit `main` directly.
- Never commit `.env` files, credentials, backups, exports or subscriber data.
