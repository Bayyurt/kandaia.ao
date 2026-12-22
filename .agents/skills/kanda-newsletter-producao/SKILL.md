---
name: kanda-newsletter-producao
description: Use when producing an AI Newsletter by Kanda IA edition, from sourcing the stories to the preview. Publishing and sending only happen after the owner's explicit OK.
---

# AI Newsletter by Kanda IA · production

Editions go live at `kandaia.ao/newsletter/YYYY-MM-DD/` (PT) and `.../en/` (EN), on Monday, Wednesday and Friday.

1. **Top 10 mix:** exactly 2 regional slots, the single best Angola story and the single best Africa story (outside Angola) since the last edition. The other 8 are the most relevant AI and technology news worldwide. If there is no new Angola story, tell the owner in the review message and do not pad with old news.
2. **Sources:** scout widely (AI labs and researchers, tech press, Hacker News, RSS feeds, Angola and Africa tech outlets, web search). Engagement numbers are only a signal; always open and verify the original article. Never invent facts or numbers.
3. **Each story:** short title, 2–3 sentences, and a crisp 1–2 sentence "Porque importa" / "Why it matters" takeaway. Keep Angola/Africa framing natural (always in the 2 regional slots; in the 8 world stories, only mention Angola when there is a real concrete link such as USD costs, mobile-first use, local regulation, or Portuguese). Rotate angles across cards (immediate action, time/cost impact, market shift, or real local relevance). Never use "na prática".
4. **Snips:** every news card gets the real editorial image from the original article (fetched via `scripts/newsletter/snip_sources.py` using the same HTTP `og:image`/editorial + Playwright fallback pipeline as `build_ig_pack.py`), preserving its natural aspect ratio (max width `720px`, zero forced cropping, real `width`/`height` attributes), under the card title with a source caption. Never mock one up.
5. **Outputs:** the Riso web page (PT + EN, see `kanda-riso-style`), the HTML email (static logo), WhatsApp text with the link, and the Instagram pack (10 Stories `1080×1920` + 12-slide Carousel `1080×1350` + PT-AO caption via `scripts/newsletter/build_ig_pack.py`). Each language version fully in one language.
6. **No process notes** on the page, email, WhatsApp text or preview. The list of source links stays.
7. **Preview:** add `<meta name="robots" content="noindex">` and push to `nl/YYYY-MM-DD/` (and `nl/YYYY-MM-DD/en/`) in `Bayyurt/kanda-preview`. Wait for HTTP 200. Take phone (390×844) and desktop (1280×800) screenshots, plus the email preview.
8. **Review:** send the owner the preview link and screenshots. Never publish or send without an explicit OK.
9. **After the OK:** promote to `main` with `python scripts/newsletter/promote_edition.py ../ig-packs/YYYY-MM-DD/edition.json` (builds live edition, runs QA, and updates `/newsletter/`, `/`, `/ig/`, and `sitemap.xml`), check HTTP 200 on the live URLs, send the email (`python scripts/newsletter/send_email.py newsletter/YYYY-MM-DD/email.html --subject "..." --d1 --edition YYYY-MM-DD`, dry-run first, then `--live`), share the WhatsApp text, and publish the Instagram pack (`python scripts/newsletter/publish_ig.py ../ig-packs/YYYY-MM-DD --mode now`) for `@kandaia.ao`.
