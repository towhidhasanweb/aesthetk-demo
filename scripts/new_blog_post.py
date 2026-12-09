"""Create a draft: python scripts/new_blog_post.py "Your article title"."""
import argparse
from datetime import date
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('title')
    parser.add_argument('--slug')
    parser.add_argument('--category', default='Clinic news')
    args = parser.parse_args()
    slug = args.slug or re.sub(r'[^a-z0-9]+', '-', args.title.lower()).strip('-')
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug):
        parser.error('Use a slug containing lowercase letters, numbers and hyphens.')
    path = ROOT / 'content/blog/posts.json'
    posts = json.loads(path.read_text(encoding='utf-8'))
    content = ROOT / 'content/blog' / (slug + '.html')
    if content.exists() or any(p['slug'] == slug for p in posts):
        parser.error('That article already exists; choose a different slug.')
    posts.append({'slug': slug, 'title': args.title, 'description': 'Add an article summary before publishing.', 'category': args.category,
                  'author': 'Shenfield Private GP', 'date': date.today().isoformat(), 'status': 'draft',
                  'image': 'assets/img/choose-care.webp', 'image_alt': 'A welcoming clinic setting'})
    content.write_text('<p>Write your introduction here.</p>\n<h2>First section</h2>\n<p>Add approved article content here.</p>\n', encoding='utf-8')
    path.write_text(json.dumps(posts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print('Created draft: content/blog/' + slug + '.html')
    print('Edit content and metadata, then set status to published and rebuild.')


if __name__ == '__main__':
    main()
