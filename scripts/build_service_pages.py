"""Rebuild clean URL pages using the current site shell and service templates.
Run: python scripts/build_service_pages.py
"""
from pathlib import Path
import html
import json
import re
from build_blog import blog_pages, update_sitemap

ROOT = Path(__file__).resolve().parents[1]

def build():
    source = (ROOT / 'service-pages/site-shell.html').read_text(encoding='utf-8')
    routes = json.loads((ROOT / 'service-pages/routes.json').read_text(encoding='utf-8'))
    blog = blog_pages(ROOT)
    routes.update({key: page['meta'] for key, page in blog.items()})
    for key, meta in routes.items():
        document = source
        template = ROOT / 'service-pages' / (key + '.html')
        if template.exists() or key in blog:
            body = blog[key]['body'] if key in blog else template.read_text(encoding='utf-8')
            # Keep section links on related pages working after a full navigation.
            def anchor_link(match):
                tag = match[0]
                anchor = re.search(r'data-anchor="([^"]+)"', tag)
                if anchor:
                    tag = re.sub(r'href="([^"#]+)"', lambda link: 'href="' + link[1] + '#' + anchor[1] + '"', tag, count=1)
                return tag
            body = re.sub(r'<a\b[^>]*>', anchor_link, body)
            document = document.replace('<!-- PAGE_CONTENT -->', body, 1)
        assert 'id="page-' + key + '"' in document, key
        document = document.replace('id="page-' + key + '"', 'id="page-' + key + '" data-service-page="true"', 1)
        document = re.sub(r'(<main class="page)(" id="page-' + re.escape(key) + '")', r'\1 active\2', document, count=1)
        # All assets and existing legal-page links resolve from the site root.
        depth = len([part for part in meta['path'].split('/') if part])
        base_href = '../' * depth if depth else './'
        document = document.replace('<head>', '<head>\n    <base href="' + base_href + '" />', 1)
        document = document.replace('<!-- PAGE_CANONICAL -->', '<link rel="canonical" href="https://shenfieldprivategp.com' + meta['path'] + '" />')
        if key != 'home':
            document = re.sub(r'<title>.*?</title>', '<title>' + html.escape(meta['title']) + '</title>', document, count=1, flags=re.S)
            document = re.sub(r'(<meta\s+name="description"\s+content=")[^"]*("\s*/?>)', lambda m: m[1] + html.escape(meta['desc'], quote=True) + m[2], document, count=1)
            head = ''
            if key in blog:
                head += '<link rel="stylesheet" href="assets/blog.css" />\n'
                for schema in blog[key]['schema']:
                    head += '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
                for name, value in {'og:type': 'article' if key != 'blog' else 'website', 'og:title': meta['title'], 'og:description': meta['desc'], 'og:url': 'https://shenfieldprivategp.com' + meta['path'], 'og:image': 'https://shenfieldprivategp.com/' + blog[key]['image']}.items():
                    head += '<meta property="' + name + '" content="' + html.escape(value, quote=True) + '" />\n'
            if meta.get('faq'):
                schema = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
                    {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in meta['faq']
                ]}
                head += '<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace('</', '<\\/') + '</script>\n'
            document = document.replace('</head>', head + '</head>', 1)
        assert len(re.findall(r'<main\b', document)) == 1, key
        assert len(re.findall(r'<h1\b', document)) == 1, key
        target = ROOT / meta['path'].strip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document, encoding='utf-8', newline='\n')
    update_sitemap(ROOT, blog)
    print('Built ' + str(len(routes)) + ' clean URL pages.')

if __name__ == '__main__':
    build()
