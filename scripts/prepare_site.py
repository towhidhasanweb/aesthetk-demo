"""Stage public output only; keep draft article sources out of the deployment."""
from pathlib import Path
import json
import shutil
from build_blog import blog_pages

ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / '_site'


def main():
    # GitHub Actions starts from a fresh checkout; refuse to merge stale output.
    if DESTINATION.exists():
        raise SystemExit('_site already exists. Use a fresh staging directory/check-out.')
    DESTINATION.mkdir()
    for source in ROOT.iterdir():
        if source.is_file() and (source.suffix.lower() in ('.html', '.jpg', '.jpeg', '.png', '.webp') or source.name in ('CNAME', 'robots.txt', 'sitemap.xml')):
            shutil.copy2(source, DESTINATION / source.name)
    shutil.copytree(ROOT / 'assets', DESTINATION / 'assets')
    shutil.copytree(ROOT / 'admin', DESTINATION / 'admin')
    routes = json.loads((ROOT / 'service-pages/routes.json').read_text(encoding='utf-8'))
    routes.update({key: value['meta'] for key, value in blog_pages(ROOT).items()})
    for meta in routes.values():
        relative = meta['path'].strip('/')
        if not relative:
            continue
        target = DESTINATION / relative
        target.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / relative / 'index.html', target / 'index.html')
    print('Staged public pages and assets in _site; draft sources excluded.')


if __name__ == '__main__':
    main()
