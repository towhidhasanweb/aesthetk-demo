"""Static blog content, listing, article metadata and sitemap integration."""
from datetime import date
from html import escape
import json
import re
from xml.etree import ElementTree as ET
from site_navigation import blog_services

ORIGIN = 'https://shenfieldprivategp.com'
NS = 'http://www.sitemaps.org/schemas/sitemap/0.9'


def load_posts(root):
    posts = json.loads((root / 'content/blog/posts.json').read_text(encoding='utf-8'))
    seen = set()
    published = []
    for post in posts:
        slug = post['slug']
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', slug) or slug in seen:
            raise ValueError('Invalid or duplicate blog slug: ' + slug)
        seen.add(slug)
        if post['status'] not in ('draft', 'published'):
            raise ValueError('Invalid blog status: ' + slug)
        if post['status'] == 'draft':
            continue
        date.fromisoformat(post['date'])
        for field in ('title', 'description', 'category', 'author', 'image'):
            if not post.get(field, '').strip():
                raise ValueError('Missing ' + field + ': ' + slug)
        if not (root / post['image']).is_file():
            raise ValueError('Missing blog image: ' + post['image'])
        post = dict(post)
        post['body'] = (root / 'content/blog' / (slug + '.html')).read_text(encoding='utf-8')
        if post.get('service_directory'):
            routes = json.loads((root / 'service-pages/routes.json').read_text(encoding='utf-8'))
            post['body'] = re.sub(r'(<h2>Explore our services</h2>\s*<p>.*?</p>).*?(?=<h2>Plan your visit</h2>)', lambda match: match[1] + '\n' + blog_services(routes) + '\n', post['body'], count=1, flags=re.S)
        if re.search(r'<(?:h1|main)\b', post['body'], re.I):
            raise ValueError('Use h2/h3 inside blog articles: ' + slug)
        post['path'] = '/blog/' + slug + '/'
        words = re.sub(r'<[^>]+>', ' ', post['body']).split()
        post['minutes'] = max(1, (len(words) + 199) // 200)
        published.append(post)
    return sorted(published, key=lambda p: (p['date'], p['slug']), reverse=True)


def display_date(value):
    return date.fromisoformat(value).strftime('%d %B %Y').lstrip('0')


def card(post):
    e = escape
    return f'''<article class="blog-card" data-blog-card data-category="{e(post['category'], quote=True)}">
      <a href="{post['path']}" class="blog-card-image"><img class="{'blog-image-contain' if post.get('image_fit') == 'contain' else ''}" src="{e(post['image'], quote=True)}" alt="{e(post.get('image_alt', post['title']), quote=True)}" loading="lazy" width="640" height="400" /></a>
      <div class="blog-card-body"><span class="kick blue">{e(post['category'])}</span>
      <p class="blog-meta"><time datetime="{post['date']}">{display_date(post['date'])}</time> · {post['minutes']} min read</p>
      <h2><a href="{post['path']}">{e(post['title'])}</a></h2><p>{e(post['description'])}</p>
      <a class="blog-read" href="{post['path']}">Read article <span aria-hidden="true">→</span></a></div></article>'''


FILTER_SCRIPT = '''<script>
(() => {
  const search = document.getElementById('blog-search');
  const category = document.getElementById('blog-category');
  const cards = Array.from(document.querySelectorAll('[data-blog-card]'));
  const more = document.getElementById('blog-more');
  const status = document.getElementById('blog-status');
  const empty = document.getElementById('blog-empty');
  let limit = 6;
  function filter(reset) {
    if (reset) limit = 6;
    const query = search.value.trim().toLocaleLowerCase();
    const matches = cards.filter(card =>
      (!category.value || card.dataset.category === category.value) &&
      (!query || card.textContent.toLocaleLowerCase().includes(query)));
    cards.forEach(card => { card.hidden = true; });
    matches.slice(0, limit).forEach(card => { card.hidden = false; });
    empty.hidden = matches.length > 0;
    more.hidden = matches.length <= limit;
    status.textContent = matches.length ? 'Showing ' + Math.min(limit, matches.length) + ' of ' + matches.length + ' articles' : 'No articles found';
  }
  document.getElementById('blog-filters').hidden = false;
  search.addEventListener('input', () => filter(true));
  category.addEventListener('change', () => filter(true));
  document.getElementById('blog-reset').addEventListener('click', () => {
    search.value = ''; category.value = ''; filter(true); search.focus();
  });
  more.addEventListener('click', () => { limit += 6; filter(false); });
  filter(true);
})();
</script>'''


def blog_pages(root):
    posts = load_posts(root)
    options = ''.join('<option>' + escape(c) + '</option>' for c in sorted({p['category'] for p in posts}))
    listing = f'''<main class="page" id="page-blog">
      <div class="pagehead"><div class="container"><div class="crumb"><a href="/">Home</a> / Blog</div>
      <h1>From the clinic</h1><p class="sub">News, clinic updates and guides from Shenfield Private GP.</p></div></div>
      <section><div class="container">
      <div id="blog-filters" class="blog-filters" hidden><div><label for="blog-search">Search articles</label><input type="search" id="blog-search" placeholder="Search the blog" /></div>
      <div><label for="blog-category">Category</label><select id="blog-category"><option value="">All categories</option>{options}</select></div>
      <button class="btn btn-outline" id="blog-reset" type="button">Clear filters</button></div>
      <p id="blog-status" class="blog-meta" role="status" aria-live="polite"></p>
      <div class="blog-grid">{''.join(card(p) for p in posts)}</div>
      <p id="blog-empty" class="blog-empty" {'hidden' if posts else ''}>No articles to show. Please check back for updates.</p>
      <div class="center"><button id="blog-more" class="btn btn-outline" type="button" hidden>Load more articles</button></div>
      </div></section>{FILTER_SCRIPT}</main>'''
    blog_schema = {'@context': 'https://schema.org', '@type': 'Blog', 'name': 'Shenfield Private GP Blog', 'url': ORIGIN + '/blog/',
                   'blogPost': [{'@type': 'BlogPosting', 'headline': p['title'], 'url': ORIGIN + p['path'], 'datePublished': p['date']} for p in posts]}
    pages = {'blog': {'meta': {'path': '/blog/', 'title': 'Blog & Clinic News | Shenfield Private GP', 'desc': 'Read clinic news, updates and guides from Shenfield Private GP in Shenfield, Brentwood.'},
                      'body': listing, 'schema': [blog_schema], 'image': 'assets/img/choose-care.webp'}}
    for post in posts:
        key = 'blog-' + post['slug']
        related = [p for p in posts if p['slug'] != post['slug']][:3]
        related_html = '<section class="container"><h2>More from the clinic</h2><div class="blog-grid">' + ''.join(card(p) for p in related) + '</div></section>' if related else ''
        body = f'''<main class="page" id="page-{key}"><article>
          <div class="pagehead"><div class="container blog-article-width"><div class="crumb"><a href="/">Home</a> / <a href="/blog/">Blog</a></div>
          <span class="kick blue">{escape(post['category'])}</span><h1>{escape(post['title'])}</h1><p class="sub">{escape(post['description'])}</p>
          <p class="blog-meta">By {escape(post['author'])} · <time datetime="{post['date']}">{display_date(post['date'])}</time> · {post['minutes']} min read</p></div></div>
          <div class="container blog-article-width"><img class="blog-cover {'blog-cover-contain' if post.get('image_fit') == 'contain' else ''}" src="{escape(post['image'], quote=True)}" alt="{escape(post.get('image_alt', post['title']), quote=True)}" width="960" height="600" />
          <div class="blog-prose">{post['body']}</div><p class="blog-back"><a class="btn btn-outline" href="/blog/">← All articles</a></p></div>
          </article>{related_html}</main>'''
        schema = {'@context': 'https://schema.org', '@type': 'BlogPosting', 'headline': post['title'], 'description': post['description'],
                  'datePublished': post['date'], 'dateModified': post.get('updated', post['date']), 'url': ORIGIN + post['path'],
                  'mainEntityOfPage': ORIGIN + post['path'], 'image': ORIGIN + '/' + post['image'],
                  'author': {'@type': 'Organization', 'name': post['author'], 'url': ORIGIN + '/'},
                  'publisher': {'@type': 'Organization', 'name': 'Shenfield Private GP', 'url': ORIGIN + '/'}}
        pages[key] = {'meta': {'path': post['path'], 'title': post['title'] + ' | Shenfield Private GP', 'desc': post['description']},
                      'body': body, 'schema': [schema], 'image': post['image']}
    return pages


def update_sitemap(root, pages):
    path = root / 'sitemap.xml'
    tree = ET.parse(path)
    sitemap = tree.getroot()
    for entry in list(sitemap):
        location = entry.find('{' + NS + '}loc')
        if location is not None and location.text and location.text.startswith(ORIGIN + '/blog/'):
            sitemap.remove(entry)
    for page in pages.values():
        entry = ET.SubElement(sitemap, '{' + NS + '}url')
        ET.SubElement(entry, '{' + NS + '}loc').text = ORIGIN + page['meta']['path']
    ET.register_namespace('', NS)
    ET.indent(tree, space='  ')
    tree.write(path, encoding='UTF-8', xml_declaration=True)
    # Unpublished/deleted posts must not remain reachable as stale generated pages.
    current = {page['meta']['path'] for page in pages.values()}
    for output in (root / 'blog').glob('*/index.html'):
        route = '/blog/' + output.parent.name + '/'
        if route not in current and 'id="page-blog-' in output.read_text(encoding='utf-8'):
            output.unlink()
