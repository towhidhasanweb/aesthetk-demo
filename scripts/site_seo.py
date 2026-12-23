"""SEO metadata and structured data derived from visible page content."""
from html import escape
from html.parser import HTMLParser
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

ORIGIN = 'https://shenfieldprivategp.com'
DOCTIFY = 'https://www.doctify.com/uk/practice/shenfield-private-gp'
IMAGE = 'assets/img/choose-care.webp'
TITLES = {
    'home': 'Private GP in Shenfield, Brentwood | Shenfield Private GP',
    'gp': 'Private GP Brentwood, £145 | Shenfield Private GP',
    'skin': 'Skin Clinic Brentwood | Shenfield Private GP',
    'womens': "Women's Health & Gynaecology | Shenfield Private GP",
    'mental': 'Mental Health Essex | Shenfield Private GP',
    'cardiology': 'Cardiology Tests Essex | Shenfield Private GP',
    'corporate': 'Corporate Medicals Essex | Shenfield Private GP',
    'pricing': 'Prices | Shenfield Private GP, Brentwood',
    'team': 'Our Doctors and Team | Shenfield Private GP',
    'careers': 'Careers | Shenfield Private GP',
    'contact': 'Contact and Opening Hours | Shenfield Private GP',
    'molemapping': 'Digital Mole Mapping Essex | Shenfield Private GP',
    'molecheck': 'Mole & Skin Checks Brentwood | Shenfield Private GP',
    'moleremoval': 'Mole & Cyst Removal Essex | Shenfield Private GP',
    'skintag': 'Skin Tag Removal Brentwood | Shenfield Private GP',
    'menopause': 'Menopause Clinic Brentwood | Shenfield Private GP',
    'adhd': 'ADHD Assessment Essex | Shenfield Private GP',
    'psychiatrist': 'Private Psychiatrist Essex | Shenfield Private GP',
    'memory': 'Memory Assessment Essex | Shenfield Private GP',
    'capacity': 'Mental Capacity Assessments | Shenfield Private GP',
    'healthcheck': 'Private Health Checks Essex | Shenfield Private GP',
    'heart': 'Heart Tests Essex | Shenfield Private GP',
    'weight': 'Weight Loss Brentwood | Shenfield Private GP',
    'gpessex': 'Private GP Essex | Shenfield Private GP',
    'gpshenfield': 'Private GP Shenfield | Shenfield Private GP',
    'earwax': 'Ear Wax Removal Brentwood | Shenfield Private GP',
    'smear': 'Private Smear Test Essex | Shenfield Private GP',
}


class Node:
    def __init__(self, tag='', attrs=()):
        self.tag, self.attrs, self.children = tag, dict(attrs), []

    def text(self):
        return ' '.join(' '.join(c.text() if isinstance(c, Node) else c for c in self.children).split())

    def find(self, predicate):
        result = [self] if predicate(self) else []
        for child in self.children:
            if isinstance(child, Node):
                result.extend(child.find(predicate))
        return result


class DOM(HTMLParser):
    def __init__(self, source):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.stack = [self.root]
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs)
        self.stack[-1].children.append(node)
        if tag not in {'img', 'br', 'hr', 'input', 'meta', 'link', 'source', 'area', 'base', 'embed', 'wbr'}:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for index in range(len(self.stack) - 1, 0, -1):
            if self.stack[index].tag == tag:
                self.stack = self.stack[:index]
                break

    def handle_data(self, data):
        self.stack[-1].children.append(data)


def has_class(node, name):
    return name in node.attrs.get('class', '').split()


def faq_schema(source):
    questions = []
    for accordion in DOM(source).root.find(lambda n: has_class(n, 'acc')):
        q = accordion.find(lambda n: has_class(n, 'q'))
        a = accordion.find(lambda n: has_class(n, 'a'))
        if q and a and q[0].text() and a[0].text():
            questions.append({'@type': 'Question', 'name': q[0].text(), 'acceptedAnswer': {'@type': 'Answer', 'text': a[0].text()}})
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': questions} if questions else None


def clinic_schema():
    # Hours, coordinates and rating are deliberately omitted until confirmed.
    routes = json.loads((Path(__file__).resolve().parents[1] / 'service-pages/routes.json').read_text(encoding='utf-8'))
    services = [{'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': TITLES.get(key, meta['title']).split(' | ')[0], 'url': ORIGIN + meta['path'], 'provider': {'@id': ORIGIN + '/#clinic'}}} for key, meta in routes.items() if key not in {'home', 'team', 'pricing', 'careers', 'contact'} and not meta.get('coming_soon') and not meta.get('location_page')]
    return {'@context': 'https://schema.org', '@type': 'MedicalClinic', '@id': ORIGIN + '/#clinic',
            'name': 'Shenfield Private GP', 'alternateName': 'Aesthetk by Dr K', 'legalName': 'Aesthetk Ltd',
            'url': ORIGIN + '/', 'telephone': '+44 1277 503503', 'email': 'contact@shenfieldprivategp.com',
            'image': ORIGIN + '/' + IMAGE, 'logo': ORIGIN + '/assets/logo/LogoText.webp',
            'address': {'@type': 'PostalAddress', 'streetAddress': 'First Floor, 40 Hutton Road', 'addressLocality': 'Shenfield, Brentwood', 'addressRegion': 'Essex', 'postalCode': 'CM15 8LB', 'addressCountry': 'GB'},
            'areaServed': ['Essex', 'Shenfield', 'Brentwood', 'Chelmsford', 'Romford', 'Upminster', 'Billericay'],
            'medicalSpecialty': ['https://schema.org/' + s for s in ['PrimaryCare', 'Dermatology', 'Gynecologic', 'Psychiatric', 'Cardiovascular']],
            'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Clinic services', 'itemListElement': services},
            'sameAs': ['https://www.cqc.org.uk/location/1-19882077109', DOCTIFY]}


def physician_schema(team_source):
    physicians = []
    for card in DOM(team_source).root.find(lambda n: has_class(n, 'doc')):
        titles = card.find(lambda n: n.tag == 'h3')
        roles = card.find(lambda n: has_class(n, 'role-chip'))
        if not titles:
            continue
        name = titles[0].text()
        if not name.startswith(('Dr ', 'Mr Kaushik', 'Miss Srividya')):
            continue
        slug = re.sub('[^a-z0-9]+', '-', name.lower()).strip('-')
        record = {'@type': 'Physician', '@id': ORIGIN + '/our-team/#' + slug, 'name': name,
                  'url': ORIGIN + '/our-team/#' + slug, 'description': roles[0].text() if roles else 'Medical practitioner',
                  'address': clinic_schema()['address']}
        if name == 'Miss Srividya Seshadri':
            record['description'] += ' — consultant clinic coming soon.'
        else:
            record['parentOrganization'] = {'@id': ORIGIN + '/#clinic'}
        physicians.append(record)
    return {'@context': 'https://schema.org', '@graph': physicians}


def metadata(key, meta):
    result = dict(meta)
    result['title'] = TITLES.get(key, meta['title'])
    if len(result['title']) > 60:
        result['title'] = result['title'][:57].rsplit(' ', 1)[0] + '…'
    result['desc'] = ' '.join(result['desc'].split())
    if len(result['desc']) > 160:
        result['desc'] = result['desc'][:157].rsplit(' ', 1)[0] + '…'
    return result


def service_navigation(key, routes):
    excluded = {'home', 'team', 'careers', 'contact', 'pricing', 'blog'}
    service_keys = [name for name in routes if name not in excluded and not name.startswith('blog-') and not routes[name].get('location_page')]
    def link(name):
        return '<a href="' + routes[name]['path'] + '">' + escape(TITLES.get(name, routes[name]['title']).split(' | ')[0]) + '</a>'
    if key == 'home':
        return '<nav class="container service-directory" aria-label="All services"><details><summary>Explore all our services</summary><div class="service-links">' + ''.join(link(name) for name in service_keys) + '</div></details></nav>'
    if key not in service_keys:
        return ''
    related = {
        'gp': ['healthcheck', 'earwax', 'scars'], 'molemapping': ['molecheck', 'moleremoval'], 'molecheck': ['molemapping', 'skintag'],
        'moleremoval': ['molecheck', 'skintag', 'scars'], 'skin': ['molemapping', 'moleremoval', 'scars'], 'womens': ['menopause', 'smear'],
        'menopause': ['womens', 'smear'], 'smear': ['womens', 'menopause'], 'mental': ['psychiatrist', 'memory'],
        'scars': ['gp', 'skin', 'moleremoval'],
        'miscarriage': ['fertility', 'womens'], 'fertility': ['miscarriage', 'womens'],
        'adhd': ['mental', 'psychiatrist'], 'psychiatrist': ['memory', 'capacity'], 'memory': ['capacity', 'psychiatrist'],
        'capacity': ['memory', 'psychiatrist'], 'healthcheck': ['heart', 'gp'], 'heart': ['cardiology', 'healthcheck'],
        'weight': ['healthcheck', 'gp'], 'earwax': ['gp', 'healthcheck'], 'corporate': ['healthcheck', 'molemapping'],
    }.get(key, ['gp', 'healthcheck'])
    return '<nav class="container service-directory" aria-label="Related services"><h2>Explore related care</h2><div class="service-links">' + link('team') + link('pricing') + ''.join(link(name) for name in related if name != key) + '</div></nav>'


def head_tags(meta, body, key, team_source, extra=(), image=IMAGE):
    tags = []
    for prop, value in {'og:type': 'article' if key.startswith('blog-') else 'website', 'og:site_name': 'Shenfield Private GP',
                        'og:title': meta['title'], 'og:description': meta['desc'], 'og:url': ORIGIN + meta['path'],
                        'og:image': ORIGIN + '/' + image, 'og:image:alt': 'Shenfield Private GP', 'og:locale': 'en_GB'}.items():
        tags.append('<meta property="' + prop + '" content="' + escape(value, quote=True) + '" />')
    tags.append('<meta name="twitter:card" content="summary_large_image" />')
    schemas = [clinic_schema(), *extra]
    faq = faq_schema(body)
    if faq:
        schemas.append(faq)
    if key == 'team':
        schemas.append(physician_schema(team_source))
    for schema in schemas:
        tags.append('<script type="application/ld+json">' + json.dumps(schema, ensure_ascii=False).replace('</', '<\\/') + '</script>')
    return '\n'.join(tags) + '\n'


def update_legal_pages(root, team_source):
    from site_layout import sync_legal_layout
    from site_navigation import render_menu
    routes = json.loads((root / 'service-pages/routes.json').read_text(encoding='utf-8'))
    legal = {'privacy-policy.html': 'Privacy Policy', 'cookie-policy.html': 'Cookie Policy', 'gdpr-policy.html': 'GDPR Policy', 'terms-of-service.html': 'Terms of Service', 'disclaimer.html': 'Patient Notice'}
    legacy = {'gp': 'private-gp-brentwood', 'skin': 'skin-clinic-brentwood', 'womens': 'womens-health-essex', 'mental': 'mental-health-essex', 'team': 'our-team', 'careers': 'join-our-team', 'cardiology': 'cardiology-essex', 'corporate': 'corporate-health-checks', 'pricing': 'prices', 'contact': 'contact'}
    for filename, name in legal.items():
        path = root / filename
        source = sync_legal_layout(path.read_text(encoding='utf-8'), root)
        source = re.sub(r'<nav class="menu" id="menu"[^>]*>.*?</nav>', render_menu(routes), source, count=1, flags=re.S)
        if 'assets/service-menu.js' not in source:
            source = source.replace('</head>', '<link rel="stylesheet" href="assets/service-menu.css" /><script src="assets/service-menu.js" defer></script></head>', 1)
        source = re.sub(r'<!-- SEO_START -->.*?<!-- SEO_END -->\s*', '', source, flags=re.S)
        source = re.sub(r'<link\s+rel="canonical"[^>]*>\s*', '', source)
        source = re.sub(r'href="index.html#/([a-z]+)"', lambda m: 'href="/' + legacy[m[1]] + '/"' if m[1] in legacy else m[0], source)
        meta = {'path': '/' + filename, 'title': name + ' | Shenfield Private GP', 'desc': name + ' for Shenfield Private GP, operated by Aesthetk Ltd at First Floor, 40 Hutton Road, Shenfield, Brentwood, Essex CM15 8LB.'}
        source = re.sub(r'<title>.*?</title>', '<title>' + escape(meta['title']) + '</title>', source, count=1, flags=re.S)
        source = re.sub(r'<meta\s+name="description"[^>]*>', '', source)
        head = '<!-- SEO_START -->\n<link rel="canonical" href="' + ORIGIN + meta['path'] + '" />\n<meta name="description" content="' + escape(meta['desc'], quote=True) + '" />\n' + head_tags(meta, source, filename, team_source) + '<!-- SEO_END -->\n'
        path.write_text(source.replace('</head>', head + '</head>', 1), encoding='utf-8')
    ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    tree = ET.parse(root / 'sitemap.xml')
    existing = {node.text for node in tree.findall('.//{' + ns + '}loc')}
    for filename in legal:
        location = ORIGIN + '/' + filename
        if location not in existing:
            entry = ET.SubElement(tree.getroot(), '{' + ns + '}url')
            ET.SubElement(entry, '{' + ns + '}loc').text = location
    ET.register_namespace('', ns)
    ET.indent(tree, space='  ')
    tree.write(root / 'sitemap.xml', encoding='UTF-8', xml_declaration=True)


def update_route_sitemap(root, routes):
    ns = 'http://www.sitemaps.org/schemas/sitemap/0.9'
    tree = ET.parse(root / 'sitemap.xml')
    locations = {node.text for node in tree.findall('.//{' + ns + '}loc')}
    for meta in routes.values():
        url = ORIGIN + meta['path']
        if url not in locations:
            entry = ET.SubElement(tree.getroot(), '{' + ns + '}url')
            ET.SubElement(entry, '{' + ns + '}loc').text = url
    for meta in routes.values():
        if 'priority' not in meta:
            continue
        location = ORIGIN + meta['path']
        entry = next(node for node in tree.getroot() if node.find('{' + ns + '}loc').text == location)
        priority = entry.find('{' + ns + '}priority')
        if priority is None:
            priority = ET.SubElement(entry, '{' + ns + '}priority')
        priority.text = str(meta['priority'])
    ET.register_namespace('', ns)
    ET.indent(tree, space='  ')
    tree.write(root / 'sitemap.xml', encoding='UTF-8', xml_declaration=True)
