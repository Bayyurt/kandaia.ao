import json
import re
import unittest
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ROUTES = ['/', '/aprender/', '/experimentar/', '/comunidade/', '/solucoes/', '/aprender/aprender-com-ia/', '/aprender/escrever-melhor/', '/aprender/verificar-respostas/', '/newsletter/', '/blog/', '/blog/blood/', '/blog/luanda-creative-summit-2026/']

class Structure(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links, self.assets = [], [], []
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.append(a['id'])
        if tag == 'a':
            self.links.append(a.get('href', ''))
        if tag in ('script', 'img') and a.get('src'):
            self.assets.append(a['src'])
        if tag == 'link' and a.get('href', '').startswith('/'):
            self.assets.append(a['href'])

class MultipageSite(unittest.TestCase):
    def test_spaces_and_guides_have_real_pages(self):
        for route in ROUTES:
            with self.subTest(route=route):
                path = ROOT / route.strip('/') / 'index.html'
                self.assertTrue(path.is_file(), route)
                html = path.read_text()
                self.assertIn('<main', html)
                self.assertIn('id="b-en"', html)
                self.assertIn('lang="pt-AO"', html)
                self.assertIn('https://kandaia.ao' + route, html)
    def test_home_is_gateway_not_full_presentation(self):
        html = (ROOT / 'index.html').read_text()
        self.assertNotIn('id="prompt-goal"', html)
        self.assertNotIn('class="guide-body"', html)
        nav = re.search(r'<nav.*?</nav>', html, re.S).group(0)
        for route in ['/aprender/', '/experimentar/', '/comunidade/']:
            self.assertIn('href="' + route + '"', nav)
        self.assertNotIn('href="#', nav)
    def test_riso_mainframe_visual_identity(self):
        css = ROOT / 'assets/site.css'
        self.assertTrue(css.exists())
        text = css.read_text()
        for marker in ['.scanlines', '.vignette', '.glitch', '.holo', '.floor', '.term', 'Riso Mainframe layer', '#ff48b0', '#0078bf', '#ffe800', 'data:font/woff2;base64,', 'prefers-reduced-motion']:
            self.assertIn(marker, text)
        html = (ROOT / 'index.html').read_text()
        self.assertIn('class="scanlines"', html)
        self.assertIn('class="glitch-wrap"', html)
        self.assertIn('class="floor"', html)
    def test_all_internal_links_assets_and_metadata_are_valid(self):
        for route in ROUTES:
            path = ROOT / route.strip('/') / 'index.html'
            self.assertTrue(path.exists(), route)
            html = path.read_text()
            dom = Structure()
            dom.feed(html)
            self.assertEqual(len(dom.ids), len(set(dom.ids)), route)
            for href in dom.links:
                self.assertNotEqual(href, '#')
                if href.startswith('#'):
                    self.assertIn(href[1:], dom.ids)
                elif href.startswith('/'):
                    target = urlsplit(href).path
                    linked = ROOT / target.strip('/')
                    # Internal links point to a page (index.html) or to a real file, e.g. a full-size image.
                    self.assertTrue((linked / 'index.html').exists() or linked.is_file(), (route, href))
            for asset in dom.assets:
                clean_asset = asset.split('?')[0].split('#')[0]
                if clean_asset.startswith(('http://', 'https://', 'data:')):
                    continue
                target = (ROOT / clean_asset.lstrip('/')) if clean_asset.startswith('/') else (path.parent / clean_asset)
                self.assertTrue(target.is_file(), (route, asset))
            blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
            for block in blocks:
                data = json.loads(block)
                self.assertEqual(data['@context'], 'https://schema.org')
            self.assertNotIn('Bedri Bayyurt', html)
            self.assertNotIn('id="fundador"', html)
            self.assertNotIn('href="https://discord.gg/', html)
    def test_prompt_tool_exists_only_in_its_space(self):
        path = ROOT / 'experimentar/index.html'
        self.assertTrue(path.exists())
        html = path.read_text()
        dom = Structure()
        dom.feed(html)
        for key in ['prompt-goal','prompt-context','prompt-format','prompt-result','copy-prompt','copy-status']:
            self.assertIn(key, dom.ids)
        self.assertIn('aria-live="polite"', html)
        script = (ROOT / 'assets/site.js').read_text()
        self.assertNotIn('eval(', script)
        core_script, _, wx_script = script.partition('/* Luanda weather strip')
        self.assertNotIn('fetch(', core_script)
        if wx_script:
            self.assertIn('https://api.open-meteo.com/', wx_script)
    def test_community_and_sitemap_use_real_destinations(self):
        path = ROOT / 'comunidade/index.html'
        self.assertTrue(path.exists())
        html = path.read_text()
        self.assertIn('https://www.instagram.com/kandaia.ao/', html)
        self.assertIn('Em preparação', html)
        self.assertIn('mailto:info@kandaia.ao?subject=', html)
        tree = ET.parse(ROOT / 'sitemap.xml')
        locs = [e.text for e in tree.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        editions = set()
        for d in (ROOT / 'newsletter').iterdir():
            if d.is_dir():
                editions.add('https://kandaia.ao/newsletter/' + d.name + '/')
                if (d / 'en' / 'index.html').is_file():
                    editions.add('https://kandaia.ao/newsletter/' + d.name + '/en/')
        self.assertEqual(set(locs), {'https://kandaia.ao' + route for route in ROUTES} | editions | {'https://kandaia.ao/ig/'})
    def test_brief_pages_have_no_private_strings(self):
        for path in list((ROOT / 'newsletter').rglob('*.html')) + list((ROOT / 'brief').rglob('*.html')):
            clean = re.sub(r'data:[^"\')\s>]+', '', path.read_text(encoding='utf-8'))
            low = clean.lower()
            for credit in [
                'jean-pierre correia (digital balance) e bedri (kanda ia)',
                'jean-pierre correia (digital balance) and bedri (kanda ia)',
                'bedri (kanda ia)',
                'e ao bedri —',
                'and bedri —',
            ]:
                low = low.replace(credit, '')
            for bad in ['bedri', 'bayyurt', 'bedrialexandre', 'firstmate', 'local file only']:
                self.assertNotIn(bad, low, (str(path), bad))
    def test_brief_editions_have_preview_metadata(self):
        for d in (ROOT / 'newsletter').iterdir():
            if d.is_dir():
                html = (d / 'index.html').read_text(encoding='utf-8')
                self.assertIn('AI Newsletter by Kanda IA', html)
                self.assertNotIn('AI X Brief', html)
                if d.name >= '2026-11-13':
                    self.assertIn('https://kandaia.ao/newsletter/' + d.name + '/', html)
                en_page = d / 'en' / 'index.html'
                if en_page.is_file():
                    en_html = en_page.read_text(encoding='utf-8')
                    self.assertIn('AI Newsletter by Kanda IA', en_html)
                    self.assertNotIn('AI X Brief', en_html)
    def test_brief_stubs_redirect_to_newsletter(self):
        stubs = list((ROOT / 'brief').rglob('index.html'))
        self.assertGreaterEqual(len(stubs), 11)
        for path in stubs:
            rel = path.parent.relative_to(ROOT / 'brief')
            sub = '' if str(rel) == '.' else str(rel) + '/'
            self.assertTrue((ROOT / 'newsletter' / sub / 'index.html').exists(), path)
            url = 'https://kandaia.ao/newsletter/' + sub
            html = path.read_text()
            self.assertIn('content="0; url=' + url + '"', html)
            self.assertIn('location.replace("' + url + '"', html)
            self.assertIn('rel="canonical" href="' + url + '"', html)
            self.assertIn('property="og:url" content="' + url + '"', html)
            self.assertIn('noindex', html)

if __name__ == '__main__':
    unittest.main()
