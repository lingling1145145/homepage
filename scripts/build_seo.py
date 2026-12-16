#!/usr/bin/env python3
"""Generate robots.txt and sitemap.xml from data/site.json."""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_PATH = os.path.join(ROOT, 'data', 'site.json')
DOMAIN = 'https://lingliong.loc.cc'
TZ = datetime.timezone(datetime.timedelta(hours=8))


def main():
    with open(SITE_PATH, encoding='utf-8') as f:
        site = json.load(f)
    stamps = [site.get('updatedAt') or 0]
    for key in ('resources', 'apps'):
        for it in site.get(key) or []:
            stamps.append(it.get('updatedAt') or 0)
            stamps.append(it.get('createdAt') or 0)
    ts = max([x for x in stamps if isinstance(x, (int, float))] or [0])
    if ts > 0:
        d = datetime.datetime.fromtimestamp(ts / 1000.0, TZ).date()
    else:
        d = datetime.datetime.now(TZ).date()
    lastmod = d.isoformat()

    robots = (
        'User-agent: *\n'
        'Allow: /\n'
        'Disallow: /admin.html\n'
        '\n'
        f'Sitemap: {DOMAIN}/sitemap.xml\n'
    )
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        '  <url>\n'
        f'    <loc>{DOMAIN}/</loc>\n'
        f'    <lastmod>{lastmod}</lastmod>\n'
        '    <changefreq>weekly</changefreq>\n'
        '    <priority>1.0</priority>\n'
        '  </url>\n'
        '</urlset>\n'
    )
    with open(os.path.join(ROOT, 'robots.txt'), 'w', encoding='utf-8') as f:
        f.write(robots)
    with open(os.path.join(ROOT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write(sitemap)
    print('robots.txt / sitemap.xml updated, lastmod', lastmod)


if __name__ == '__main__':
    main()