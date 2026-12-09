"""Run with: python -m unittest discover -s scripts -p test_blog.py"""
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET

from build_blog import blog_pages, load_posts, update_sitemap, NS


class BlogTest(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.root = Path(self.directory.name)
        (self.root / 'content/blog').mkdir(parents=True)
        (self.root / 'image.webp').write_bytes(b'image')
        (self.root / 'sitemap.xml').write_text('<urlset xmlns="' + NS + '"><url><loc>https://shenfieldprivategp.com/</loc></url></urlset>')

    def tearDown(self):
        self.directory.cleanup()

    def save(self, posts):
        (self.root / 'content/blog/posts.json').write_text(json.dumps(posts), encoding='utf-8')
        for p in posts:
            (self.root / 'content/blog' / (p['slug'] + '.html')).write_text('<p>Article text.</p><h2>A section</h2>', encoding='utf-8')

    def post(self, slug='article', status='published', date='2026-12-09'):
        return {'slug': slug, 'status': status, 'date': date, 'title': 'Title & details', 'description': 'Description', 'category': 'Clinic news', 'author': 'Clinic', 'image': 'image.webp'}

    def test_drafts_excluded_and_newest_first(self):
        self.save([self.post('older', date='2026-12-01'), self.post('private-draft', 'draft'), self.post('newest')])
        self.assertEqual([p['slug'] for p in load_posts(self.root)], ['newest', 'older'])
        pages = blog_pages(self.root)
        self.assertEqual(len(pages), 3)
        self.assertNotIn('private-draft', pages['blog']['body'])
        self.assertIn('Title &amp; details', pages['blog']['body'])
        self.assertEqual(pages['blog-newest']['schema'][0]['@type'], 'BlogPosting')

    def test_duplicate_and_unsafe_slugs_rejected(self):
        for posts in [[self.post(), self.post()], [self.post('../unsafe')]]:
            (self.root / 'content/blog/posts.json').write_text(json.dumps(posts))
            if len(posts) > 1:
                (self.root / 'content/blog/article.html').write_text('<p>Article</p>')
            with self.assertRaises(ValueError):
                load_posts(self.root)

    def test_sitemap_rebuild_and_unpublishing(self):
        self.save([self.post()])
        update_sitemap(self.root, blog_pages(self.root))
        update_sitemap(self.root, blog_pages(self.root))
        locations = ET.parse(self.root / 'sitemap.xml').findall('.//{' + NS + '}loc')
        self.assertEqual(len(locations), 3)
        stale = self.root / 'blog/article/index.html'
        stale.parent.mkdir(parents=True)
        stale.write_text('<main id="page-blog-article"></main>')
        self.save([self.post(status='draft')])
        update_sitemap(self.root, blog_pages(self.root))
        self.assertFalse(stale.exists())
        self.assertEqual(len(ET.parse(self.root / 'sitemap.xml').findall('.//{' + NS + '}loc')), 2)


if __name__ == '__main__':
    unittest.main()
