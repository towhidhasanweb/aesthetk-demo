"""Client-approved location links and holiday timetable."""
from pathlib import Path
import json
import unittest
from site_seo import DOM, has_class
from site_navigation import blog_services, render_menu

ROOT = Path(__file__).resolve().parents[1]


class ClientChangesTest(unittest.TestCase):
    def test_location_links_only_in_serving_line(self):
        routes = json.loads((ROOT / 'service-pages/routes.json').read_text(encoding='utf-8'))
        menu = DOM(render_menu(routes)).root
        menu_paths = [n.attrs.get('href') for n in menu.find(lambda n: n.tag == 'a')]
        directory = DOM(blog_services(routes)).root
        blog_paths = [n.attrs.get('href') for n in directory.find(lambda n: n.tag == 'a')]
        home = (ROOT / 'index.html').read_text(encoding='utf-8')
        areas = DOM(home).root.find(lambda n: has_class(n, 'serving-areas'))[0]
        links = {n.text(): n.attrs['href'] for n in areas.find(lambda n: n.tag == 'a')}
        self.assertTrue(areas.text().startswith('Serving in and around Essex'))
        self.assertEqual(set(links), {'Essex', 'Shenfield', 'Brentwood', 'Chelmsford', 'Romford', 'Upminster', 'Billericay'})
        self.assertNotIn('Southend', home)
        for key, meta in routes.items():
            if not meta.get('location_page'):
                continue
            self.assertNotIn(meta['path'], menu_paths)
            self.assertNotIn(meta['path'], blog_paths)
            page = (ROOT / meta['path'].strip('/') / 'index.html').read_text(encoding='utf-8')
            self.assertIn('40 Hutton Road', page)
            self.assertNotIn('Southend', page)
        for location, url in links.items():
            self.assertTrue((ROOT / url.strip('/') / 'index.html').is_file(), location)

    def test_complete_holiday_hours(self):
        path = ROOT / 'blog/christmas-new-year-opening-hours-2026-2027/index.html'
        source = path.read_text(encoding='utf-8')
        table = DOM(source).root.find(lambda n: n.tag == 'tbody')[0]
        actual = {}
        for row in table.find(lambda n: n.tag == 'tr'):
            date = row.find(lambda n: n.tag == 'time')[0].attrs['datetime']
            actual[date] = row.find(lambda n: n.tag == 'td')[0].text()
        self.assertEqual(actual, {
            '2026-12-24': '8:00am–12pm', '2026-12-25': 'Closed', '2026-12-26': 'Closed',
            '2026-12-27': 'Closed', '2026-12-28': 'Closed (bank holiday)',
            '2026-12-29': '8:00am–4pm', '2026-12-30': '8:00am–4pm', '2026-12-31': '8:00am–4pm',
            '2027-01-01': 'Closed', '2027-01-02': '9:30am–1pm', '2027-01-03': 'Closed', '2027-01-04': '8:00am–4pm',
        })
        self.assertIn('blog-cover-contain', source)
        self.assertIn('tel:111', source)
        self.assertIn('tel:999', source)
        self.assertIn('at least a week before Christmas', source)
        posts = json.loads((ROOT / 'content/blog/posts.json').read_text(encoding='utf-8'))
        post = next(p for p in posts if p['slug'] == 'christmas-new-year-opening-hours-2026-2027')
        self.assertEqual(post['status'], 'published')
        self.assertEqual(post['image_fit'], 'contain')
        self.assertTrue((ROOT / post['image']).is_file())
        self.assertTrue(post['image'].endswith('-updated.jpeg'))
        self.assertEqual(post['updated'], '2026-12-13')

    def test_holiday_announcement(self):
        destination = '/blog/christmas-new-year-opening-hours-2026-2027/'
        for filename in ['index.html', '404.html', 'privacy-policy.html', 'cookie-policy.html', 'gdpr-policy.html', 'terms-of-service.html', 'disclaimer.html']:
            source = (ROOT / filename).read_text(encoding='utf-8')
            notices = DOM(source).root.find(lambda node: has_class(node, 'holiday-announcement'))
            self.assertEqual(len(notices), 2, filename)
            for notice in notices:
                self.assertEqual(notice.attrs['href'], destination)
                self.assertEqual(notice.text(), 'New- See Christmas and New Year’s opening hours, in blog section.')


if __name__ == '__main__':
    unittest.main()
