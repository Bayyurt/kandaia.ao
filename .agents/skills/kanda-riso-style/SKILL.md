---
name: kanda-riso-style
description: Use when designing any Kanda IA visual, page, newsletter edition, poster, social post, caption or video frame.
---

# Kanda IA · Riso Mainframe style

## Palette
- Cream paper background: `#f4eedf` (site variants `#f4efe4`, `#f5efe1`)
- Navy text: `#12204a`
- Blue ink: `#0078bf` (dark `#005b93`)
- Yellow ink: `#ffe800`
- Pink ink: `#ff48b0`

## Rules
- Riso print look: flat ink colours, slight misregistration, paper texture. No purple neon, no dark cyberpunk backgrounds.
- One accent colour per piece, one idea per piece.
- Typography: condensed display for headlines, sans for body, mono for labels. On the site: `Kanda Cond`, `Kanda Sans`, `Kanda Mono`.
- Logo: three-ink knot.
  - Web: living avatar (`assets/kanda-avatar.js`), small, unframed, top-right.
  - Email: static still (`kanda-still.png`).
  - Socials: static three-ink logo on cream.
- Mascot, when used, sits top-right, small, without a white box, with a smooth bob.
- Motion: spring easing, staggered entrances. Respect reduced motion.
- Captions: discreet, not too large, in Riso styling, never weak grey text. Never cover story numbers or the item being described.
- News visuals use real screenshots of the source page, with the source visible.
- No tagline. Never the "na prática" slogan.
- Check phone (390×844) and desktop (1280×800) before showing the owner.
- Instagram (`scripts/newsletter/build_ig_pack.py`): keep the Carousel top-right corner (`220×145px`) clear of Instagram's `X/12` and Story-reshare badges; keep `54px`/`48px` horizontal margins on the Carousel cover for the 3:4 profile grid crop; place the top-bar date + edition lockup (`DD MMM` + `ED. N`) inside the `760px` left header band so the top-right safe zone stays clear; use the split-font Front-Page Riso cover (`O que se passa no mundo da` / `INTELIGÊNCIA [ARTIFICIAL]` with tilted pink Riso stamp); rotate **4 Riso editorial layouts** (`GAZETA`, `CARTAZ`, `BLUEPRINT`, `FRONTPAGE`) across both Carousel story slides and Stories with zero back-to-back repeats (optional `ig_layout` and `ig_stat_pt` overrides in `edition.json`); write editorial PT-AO captions with a leading hook and no `[Mundo]` bracket lists.
- LinkedIn (`scripts/newsletter/build_linkedin_pack.py`): 12-slide `1080×1350` PDF document carousel reusing the same 4-layout Riso rotation, with `linkedin.com/company/kandaia · kandaia.ao` footers, `kandaia.ao/newsletter` CTA (no "link na bio" or `@kandaia.ao`), and PT-AO post copy using `→` bullets and the direct `https://kandaia.ao/newsletter/YYYY-MM-DD/` URL.
