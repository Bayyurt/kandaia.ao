import json
import re
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def edition_pages():
    pages = []
    for d in sorted((ROOT / "newsletter").iterdir()):
        if d.is_dir() and re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name):
            pages.append(d / "index.html")
            if (d / "en" / "index.html").is_file():
                pages.append(d / "en" / "index.html")
    return pages


def ld_types(text):
    types = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
        data = json.loads(block.replace("<\/", "</"))
        items = data if isinstance(data, list) else data.get("@graph", [data])
        types += [i.get("@type") for i in items if isinstance(i, dict)]
    return types


class EditionSignup(unittest.TestCase):
    def test_every_edition_has_inline_signup(self):
        pages = edition_pages()
        self.assertEqual(len(pages), 56)
        for p in pages:
            t = p.read_text(encoding="utf-8")
            with self.subTest(p=str(p.relative_to(ROOT))):
                self.assertIn('id="subscrever"', t)
                self.assertIn('href="#subscrever"', t)
                form = re.search(r'<form[^>]*data-kanda-inline-signup[^>]*>', t)
                self.assertIsNotNone(form)
                self.assertIn('method="post"', form.group(0))
                self.assertIn('action="https://kanda-api.pages.dev/api/signup"', form.group(0))
                self.assertIn('/assets/signup-capture.js?v=3', t)
                self.assertEqual(t.count('/assets/signup.js?v=7'), 1)
                self.assertIn('NewsArticle', ld_types(t))
                self.assertIn('application/rss+xml', t)
                self.assertIn('class="riso-ambient"', t)
                self.assertIn('kanda-site-top', t)
                self.assertIn('/assets/edition-shell.css?v=1', t)
                self.assertIn('/assets/edition-shell.js?v=1', t)
                self.assertNotIn('background:#05050a', t)
                for nav_url in [
                    'https://kandaia.ao/aprender/',
                    'https://kandaia.ao/experimentar/',
                    'https://kandaia.ao/comunidade/',
                    'https://kandaia.ao/newsletter/',
                    'https://kandaia.ao/blog/',
                ]:
                    self.assertIn(f'href="{nav_url}"', t)

    def test_builder_adds_signup_to_new_editions(self):
        src = (ROOT / "scripts/newsletter/build_edition.py").read_text()
        self.assertIn("signup_block(", src)
        self.assertIn("NewsArticle", src)
        self.assertIn("edition_header_html(", src)
        self.assertIn("edition_ambient_html(", src)

    def test_builder_and_qa_pass_with_unified_shell(self):
        import sys
        import tempfile
        nl_scripts = str(ROOT / "scripts/newsletter")
        if nl_scripts not in sys.path:
            sys.path.insert(0, nl_scripts)
        import build_edition
        import qa_edition
        sample = ROOT / "scripts/newsletter/example_edition.json"
        for preview in (False, True):
            with tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "ed"
                build_edition.build_edition(sample, out, build_edition.DEFAULT_TEMPLATE, preview=preview)
                errors = qa_edition.check_edition(out, preview=preview)
                self.assertEqual(errors, [], (preview, errors))


class NoJsFallback(unittest.TestCase):
    def test_signup_forms_post_to_api(self):
        for rel in ["index.html", "newsletter/index.html", "blog/index.html", "ig/index.html"]:
            t = (ROOT / rel).read_text(encoding="utf-8")
            form = re.search(r"<form[^>]*>", t).group(0)
            with self.subTest(rel=rel):
                self.assertIn('method="post"', form)
                self.assertIn('action="https://kanda-api.pages.dev/api/signup"', form)
        for rel in ["subscricao/obrigado/index.html", "subscricao/erro/index.html"]:
            t = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("noindex", t)
            self.assertIn('role="status"', t)


class Discovery(unittest.TestCase):
    def test_robots_content_signal(self):
        t = (ROOT / "robots.txt").read_text()
        self.assertIn("Content-Signal: search=yes, ai-input=yes, ai-train=no", t)
        self.assertIn("Sitemap: https://kandaia.ao/sitemap.xml", t)

    def test_llms_txt(self):
        t = (ROOT / "llms.txt").read_text()
        self.assertTrue(t.startswith("# Kanda IA"))
        for needle in ["https://kandaia.ao/newsletter/", "https://kandaia.ao/blog/", "Subscrever", "feed.xml"]:
            self.assertIn(needle, t)
        for bad in ["na prática", "em português claro", "sem ruído", "bedri", "bayyurt"]:
            self.assertNotIn(bad, t.lower())

    def test_feed_lists_editions_and_blog(self):
        root = ET.parse(ROOT / "feed.xml").getroot()
        links = [i.findtext("link") for i in root.findall("./channel/item")]
        editions = [d for d in (ROOT / "newsletter").iterdir() if d.is_dir()]
        self.assertEqual(sum("/newsletter/" in l for l in links), len(editions))
        self.assertIn("https://kandaia.ao/blog/blood/", links)
        self.assertIn("https://kandaia.ao/blog/luanda-creative-summit-2026/", links)
        import sys
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_feed
        self.assertEqual(build_feed.build(), (ROOT / "feed.xml").read_text(encoding="utf-8"))


class StructuredData(unittest.TestCase):
    def test_site_and_collection_schema(self):
        self.assertIn("WebSite", ld_types((ROOT / "index.html").read_text()))
        self.assertIn("Blog", ld_types((ROOT / "blog/index.html").read_text()))
        self.assertIn("CollectionPage", ld_types((ROOT / "newsletter/index.html").read_text()))
        self.assertIn("CollectionPage", ld_types((ROOT / "comunidade/index.html").read_text()))
        for rel in ["blog/blood/index.html", "blog/luanda-creative-summit-2026/index.html"]:
            self.assertIn("BlogPosting", ld_types((ROOT / rel).read_text()))


class Accessibility(unittest.TestCase):
    def test_language_buttons_and_cover_link_names(self):
        t = (ROOT / "index.html").read_text()
        self.assertNotIn('aria-label="Português"', t)
        self.assertNotIn('aria-label="English"', t)
        media = re.search(r'<a class="nl-feature-media"[^>]*>', t).group(0)
        self.assertNotIn("aria-label", media)

    def test_footer_headings_are_h2(self):
        for p in ROOT.rglob("index.html"):
            t = p.read_text(encoding="utf-8")
            for foot in re.findall(r"<footer.*?</footer>", t, re.S):
                self.assertNotIn("<h4", foot, str(p))

    def test_pink_tags_use_navy_text(self):
        self.assertIn(".nl-tag.ao{background:var(--pink);color:#12204a}", (ROOT / "assets/site.css").read_text())
        self.assertIn(".blog-tag.event{background:#ff48b0;color:#12204a;", (ROOT / "assets/blog.css").read_text())


if __name__ == "__main__":
    unittest.main()
