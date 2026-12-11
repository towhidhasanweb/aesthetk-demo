"""Validate built SEO output: python -m unittest discover -s scripts -p test_seo.py"""
from pathlib import Path
from html import unescape
import json
import re
import unittest
from xml.etree import ElementTree as ET
from site_seo import DOM, faq_schema, ORIGIN
from build_blog import load_posts

ROOT = Path(__file__).resolve().parents[1]


class SEOTest(unittest.TestCase):
    def schemas(self, source):
        return [json.loads(s) for s in re.findall(r'<script type="application/ld\+json">(.*?)</script>', source, re.S)]

    def test_public_sitemap_pages(self):
        locations = [x.text for x in ET.parse(ROOT / 'sitemap.xml').findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        self.assertEqual(len(locations), len(set(locations)))
        routes = json.loads((ROOT / 'service-pages/routes.json').read_text(encoding='utf-8'))
        self.assertEqual(len(locations), len(routes) + 1 + len(load_posts(ROOT)) + 5)
        for location in locations:
            self.assertTrue(location.startswith(ORIGIN + '/'))
            relative = location[len(ORIGIN):].strip('/')
            file = ROOT / relative if relative.endswith('.html') else ROOT / relative / 'index.html'
            source = file.read_text(encoding='utf-8')
            self.assertEqual(re.findall(r'<link rel="canonical" href="([^"]+)"', source), [location], relative)
            self.assertEqual(len(re.findall(r'<h1\b', source)), 1, relative)
            self.assertLessEqual(len(unescape(re.search(r'<title>(.*?)</title>', source, re.S)[1])), 60, relative)
            for name in ['og:title', 'og:description', 'og:url', 'og:image']:
                self.assertEqual(len(re.findall('property="' + name + '"', source)), 1, relative)
            schemas = self.schemas(source)
            self.assertEqual(sum(s.get('@type') == 'MedicalClinic' for s in schemas), 1, relative)
            self.assertNotIn('aggregateRating', json.dumps(schemas))
            self.assertIn('site-privacy.js', source)
            self.assertNotIn('<script async src="https://www.googletagmanager.com', source)
            expected = faq_schema(source)
            actual = [s for s in schemas if s.get('@type') == 'FAQPage']
            self.assertEqual(actual, [expected] if expected else [], relative)

    def test_team_and_stats(self):
        team = (ROOT / 'our-team/index.html').read_text(encoding='utf-8')
        graph = next(s['@graph'] for s in self.schemas(team) if '@graph' in s)
        self.assertEqual(len(graph), 8)
        for doctor in graph:
            self.assertEqual(doctor['@type'], 'Physician')
            self.assertIn('id="' + doctor['url'].split('#')[1] + '"', team)
        home = (ROOT / 'index.html').read_text(encoding='utf-8')
        self.assertEqual(re.findall(r'<span data-count="(\d+)">(\d+)</span>', home), [('30', '30'), ('7', '7'), ('50', '50')])
        main = DOM(home).root.find(lambda n: n.tag == 'main')[0]
        self.assertNotIn('-->', main.text())
        self.assertIn('data-review-carousel', home)
        self.assertIn('id="09svhqjb"', home)
        self.assertIn('doctify-widget-autoresize-plugin.js', home)
        self.assertNotIn('assets/site-reviews.js', home)
        self.assertNotIn('4.99', home)

    def test_404_and_rejected_services(self):
        source = (ROOT / '404.html').read_text(encoding='utf-8')
        self.assertIn('noindex,follow', source)
        self.assertEqual(len(re.findall(r'<main\b', source)), 1)
        pricing = (ROOT / 'prices/index.html').read_text(encoding='utf-8')
        self.assertIn('£1,875', pricing)
        self.assertIn('£2,475', pricing)
        self.assertNotIn('Contraceptive Implant Insertion', pricing)
        self.assertFalse((ROOT / 'coil-fitting-essex').exists())
        self.assertTrue((ROOT / 'private-gp-chelmsford/index.html').exists())


if __name__ == '__main__':
    unittest.main()
