"""Shared layout must reach service, blog, error and legal pages."""
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET
from site_layout import shared_layout

ROOT = Path(__file__).resolve().parents[1]


class SharedLayoutTest(unittest.TestCase):
    def test_all_public_pages_use_shared_layout(self):
        header, footer = shared_layout(ROOT)
        patterns = (r'<div class="topstrip">.*?</header>', r'<footer\b[^>]*>.*?</footer>')
        clean = lambda value: re.sub(r'\s+', ' ', value).strip()
        expected = [clean(re.search(pattern, value, re.S)[0])
                    for pattern, value in zip(patterns, (header, footer))]
        ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
        locations = ET.parse(ROOT / 'sitemap.xml').findall('.//' + ns + 'loc')
        paths = [node.text.split('shenfieldprivategp.com', 1)[1] for node in locations]
        paths.append('/404.html')
        for route in paths:
            relative = route.lstrip('/')
            path = ROOT / relative if relative.endswith('.html') else ROOT / relative / 'index.html'
            with self.subTest(route=route):
                source = path.read_text(encoding='utf-8')
                self.assertNotIn('<!-- SHARED_', source)
                for pattern, wanted in zip(patterns, expected):
                    matches = re.findall(pattern, source, re.S)
                    self.assertEqual(len(matches), 1)
                    self.assertEqual(clean(matches[0]), wanted)
