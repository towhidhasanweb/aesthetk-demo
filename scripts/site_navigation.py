"""One service grouping for header dropdowns and the blog's service directory."""
from html import escape

GROUPS = [
    ('gp', 'Private GP', [
        ('Private GP appointments', '/private-gp-brentwood/'),
        ('Health checks', '/health-check-essex/'),
        ('Ear wax removal', '/ear-wax-removal-brentwood/'),
        ('Minor surgery', '/private-gp-brentwood/#gp-surgery'),
        ('Scar & Keloid Revision', '/scar-keloid-treatment-essex/'),
        ('Cardiology diagnostics', '/cardiology-essex/'),
        ('Heart tests & ECG', '/heart-tests-essex/'),
        ('Weight management', '/weight-loss-injections-brentwood/'),
        ('Corporate medicals', '/corporate-health-checks/'),
    ]),
    ('womens', "Women's Health", [
        ('Menopause', '/menopause-clinic-brentwood/'),
        ('Recurrent miscarriage — Coming soon', '/recurrent-miscarriage-essex/'),
        ('Fertility — Coming soon', '/fertility-clinic-essex/'),
        ('Private smear test', '/private-smear-test-essex/'),
        ('GP women’s health', '/womens-health-essex/#wh-main'),
        ('Consultant gynaecology — Coming soon', '/womens-health-essex/#wh-onestop'),
    ]),
    ('mental', 'Mental Health', [
        ('Adult mental health', '/private-psychiatrist-essex/'),
        ('Children & ADHD assessments', '/adhd-assessment-essex/'),
        ('Memory & dementia care', '/memory-assessment-essex/'),
        ('Mental capacity & LPA reports', '/mental-capacity-assessment/'),
    ]),
    ('skin', 'Skin & Aesthetics', [
        ('Digital mole mapping', '/mole-mapping-essex/'),
        ('Mole & skin checks', '/mole-check-brentwood/'),
        ('Mole & cyst removal', '/mole-removal-essex/'),
        ('Skin tag removal', '/skin-tag-removal-brentwood/'),
        ('General dermatology', '/skin-clinic-brentwood/#sk-derm'),
        ('Aesthetic treatments', '/skin-clinic-brentwood/#sk-clinic'),
        ('Scar & Keloid Revision', '/scar-keloid-treatment-essex/'),
        ('Skin boosters & fillers', '/skin-clinic-brentwood/#sk-boosters'),
        ('Hyperhidrosis', '/skin-clinic-brentwood/#sk-hyper'),
    ]),
]


def render_menu(routes):
    result = ['<nav class="menu" id="menu" aria-label="Main navigation"><a href="/" data-route="home">Home</a>']
    for key, title, children in GROUPS:
        result.append('<div class="nav-service" data-service-group="' + key + '"><div class="nav-service-row">'
                      '<a href="' + routes[key]['path'] + '" data-route="' + key + '">' + escape(title) + '</a>'
                      '<button type="button" class="service-toggle" aria-label="Toggle ' + escape(title, quote=True) + ' services" aria-expanded="false" aria-controls="services-' + key + '"><span aria-hidden="true">▾</span></button></div>'
                      '<div class="service-submenu" id="services-' + key + '">')
        for label, url in children:
            result.append('<a href="' + url + '">' + escape(label) + '</a>')
        result.append('</div></div>')
    for key, label in [('team', 'Our Team'), ('pricing', 'Pricing'), ('blog', 'Blog'), ('contact', 'Contact')]:
        url = '/blog/' if key == 'blog' else routes[key]['path']
        result.append('<a href="' + url + '" data-route="' + key + '">' + label + '</a>')
    result.append('</nav>')
    return '\n'.join(result)


def blog_services(routes):
    sections = []
    # Keep the existing prose/list design: ordinary headings and linked bullets.
    covered = set()
    for key, title, children in GROUPS:
        entries = children if key == 'gp' else [(title + ' overview', routes[key]['path']), *children]
        items = []
        for label, url in entries:
            if url in covered:
                continue
            covered.add(url)
            items.append('<li><a href="' + url + '">' + escape(label) + '</a></li>')
        sections.append('<h3>' + escape(title) + '</h3>\n<ul>\n' + '\n'.join(items) + '\n</ul>')
    # New service routes cannot silently disappear from the blog directory.
    excluded = {'home', 'team', 'pricing', 'careers', 'contact'}
    extra = [(meta['title'].split(' | ')[0], meta['path']) for key, meta in routes.items() if key not in excluded and not meta.get('location_page') and meta['path'] not in covered]
    if extra:
        sections.append('<h3>More services</h3><ul>' + ''.join('<li><a href="' + url + '">' + escape(label) + '</a></li>' for label, url in extra) + '</ul>')
    return '\n'.join(sections)


def serving_areas():
    areas = [('Essex', '/private-gp-essex/'), ('Shenfield', '/private-gp-shenfield/'), ('Brentwood', '/private-gp-brentwood/'),
             ('Chelmsford', '/private-gp-chelmsford/'), ('Romford', '/private-gp-romford/'),
             ('Upminster', '/private-gp-upminster/'), ('Billericay', '/private-gp-billericay/')]
    links = ['<a href="' + url + '">' + name + '</a>' for name, url in areas]
    return '<p class="local-service-note serving-areas">Serving in and around ' + links[0] + ' — ' + ', '.join(links[1:-1]) + ' and ' + links[-1] + '.</p>'
