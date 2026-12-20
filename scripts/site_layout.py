"""Shared public header and footer, rendered into HTML at build time."""
import re


def shared_layout(root):
    from site_navigation import render_menu
    import json
    directory = root / 'service-pages/partials'
    header = (directory / 'header.html').read_text(encoding='utf-8').rstrip()
    footer = (directory / 'footer.html').read_text(encoding='utf-8').rstrip()
    routes = json.loads((root / 'service-pages/routes.json').read_text(encoding='utf-8'))
    header = re.sub(r'<nav class="menu" id="menu"[^>]*>.*?</nav>',
                    lambda _: render_menu(routes), header, count=1, flags=re.S)
    return header, footer


def render_shell(root):
    source = (root / 'service-pages/site-shell.html').read_text(encoding='utf-8')
    header, footer = shared_layout(root)
    assert source.count('<!-- SHARED_HEADER -->') == 1
    assert source.count('<!-- SHARED_FOOTER -->') == 1
    return source.replace('<!-- SHARED_HEADER -->', header).replace('<!-- SHARED_FOOTER -->', footer)


def sync_legal_layout(source, root):
    header, footer = shared_layout(root)
    source, count = re.subn(r'<div class="topstrip">.*?</header>',
                            lambda _: header, source, count=1, flags=re.S)
    assert count == 1, 'Legal page header missing'
    source, count = re.subn(r'<footer\b[^>]*>.*?</footer>',
                            lambda _: footer, source, count=1, flags=re.S)
    assert count == 1, 'Legal page footer missing'
    return source
