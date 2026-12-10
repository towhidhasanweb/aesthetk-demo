"""Rebuild clean URL pages using the current site shell and service templates.
Run: python scripts/build_service_pages.py
"""
from pathlib import Path
import html
import json
import re
from build_blog import blog_pages, update_sitemap
from site_seo import metadata, head_tags, physician_schema, service_navigation
from site_navigation import render_menu

ROOT = Path(__file__).resolve().parents[1]

def build():
    source = (ROOT / 'service-pages/site-shell.html').read_text(encoding='utf-8')
    routes = json.loads((ROOT / 'service-pages/routes.json').read_text(encoding='utf-8'))
    source = re.sub(r'<nav class="menu" id="menu"[^>]*>.*?</nav>', render_menu(routes), source, count=1, flags=re.S)
    blog = blog_pages(ROOT)
    routes.update({key: page['meta'] for key, page in blog.items()})
    team_source = (ROOT / 'service-pages/team.html').read_text(encoding='utf-8')
    for key, meta in routes.items():
        meta = metadata(key, meta)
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
            body = body.replace('</main>', service_navigation(key, routes) + '</main>', 1)
            if key not in {'home', 'team', 'careers', 'contact'} and key not in blog:
                body = re.sub(r'(<p class="sub[^"\n]*"[^>]*>.*?</p>)', r'\1<p class="doctify-note"><a href="https://www.doctify.com/uk/practice/shenfield-private-gp" target="_blank" rel="noopener">Read verified patient reviews on Doctify ↗</a></p>', body, count=1, flags=re.S)
            if key == 'team':
                for doctor in physician_schema(team_source)['@graph']:
                    slug = doctor['url'].split('#')[1]
                    body = re.sub(r'(>\s*)' + re.escape(doctor['name']) + r'(\s*</h3>)', lambda m: m[1] + '<span id="' + slug + '">' + html.escape(doctor['name']) + '</span>' + m[2], body, count=1)
            document = document.replace('<!-- PAGE_CONTENT -->', body, 1)
        assert 'id="page-' + key + '"' in document, key
        document = document.replace('id="page-' + key + '"', 'id="page-' + key + '" data-service-page="true"', 1)
        document = re.sub(r'(<main class="page)(" id="page-' + re.escape(key) + '")', r'\1 active\2', document, count=1)
        # All assets and existing legal-page links resolve from the site root.
        depth = len([part for part in meta['path'].split('/') if part])
        base_href = '../' * depth if depth else './'
        document = document.replace('<head>', '<head>\n    <base href="' + base_href + '" />', 1)
        document = document.replace('<!-- PAGE_CANONICAL -->', '<link rel="canonical" href="https://shenfieldprivategp.com' + meta['path'] + '" />')
        document = re.sub(r'<title>.*?</title>', '<title>' + html.escape(meta['title']) + '</title>', document, count=1, flags=re.S)
        document = re.sub(r'(<meta\s+name="description"\s+content=")[^"]*("\s*/?>)', lambda m: m[1] + html.escape(meta['desc'], quote=True) + m[2], document, count=1)
        head = '<link rel="stylesheet" href="assets/site-seo.css" />\n'
        if key in blog:
            head += '<link rel="stylesheet" href="assets/blog.css" />\n'
        head += head_tags(meta, body, key, team_source, extra=blog[key]['schema'] if key in blog else (), image=blog[key]['image'] if key in blog else 'assets/img/choose-care.webp')
        document = document.replace('</head>', head + '</head>', 1)
        assert len(re.findall(r'<main\b', document)) == 1, key
        assert len(re.findall(r'<h1\b', document)) == 1, key
        target = ROOT / meta['path'].strip('/') / 'index.html'
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(document, encoding='utf-8', newline='\n')
    not_found = source.replace('<!-- PAGE_CONTENT -->', '<main class="page active" id="page-not-found"><div class="pagehead"><div class="container"><h1>Page not found</h1><p class="sub">The page may have moved. Choose a service below or return to the homepage.</p><p><a class="btn btn-blue" href="/">Homepage</a> <a class="btn btn-outline" href="/private-gp-brentwood/">Private GP</a> <a class="btn btn-outline" href="/mole-mapping-essex/">Mole mapping</a> <a class="btn btn-outline" href="/contact/">Contact us</a></p></div></div></main>')
    not_found = not_found.replace('<!-- PAGE_CANONICAL -->', '').replace('<head>', '<head><base href="/" /><meta name="robots" content="noindex,follow" /><link rel="stylesheet" href="assets/site-seo.css" />')
    not_found = re.sub(r'<title>.*?</title>', '<title>Page not found | Shenfield Private GP</title>', not_found, count=1, flags=re.S)
    (ROOT / '404.html').write_text(not_found, encoding='utf-8')
    update_sitemap(ROOT, blog)
    from site_seo import update_legal_pages, update_route_sitemap
    update_route_sitemap(ROOT, routes)
    update_legal_pages(ROOT, team_source)
    print('Built ' + str(len(routes)) + ' clean URL pages.')

if __name__ == '__main__':
    build()
