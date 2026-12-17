#!/usr/bin/env python3
"""Generate robots.txt and sitemap.xml from data/site.json."""
import datetime
import json
import os
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_PATH = os.path.join(ROOT, 'data', 'site.json')
DOMAIN = 'https://lingliong.loc.cc'
TZ = datetime.timezone(datetime.timedelta(hours=8))


def load_site():
    base = os.environ.get('REPORT_API_BASE', 'https://lingliong-auth.pages.dev').rstrip('/')
    secret = os.environ.get('LINGLIONG_STATS_SECRET', '').strip()
    if secret:
        try:
            req = urllib.request.Request(base + '/api/_report/site', headers={'User-Agent': 'lingliong-seo/1.0', 'X-Stats-Secret': secret})
            with urllib.request.urlopen(req, timeout=15) as r:
                j = json.loads(r.read().decode('utf-8'))
            if isinstance(j, dict) and j.get('profile'):
                return j
        except Exception:  # noqa: BLE001
            pass
    with open(SITE_PATH, encoding='utf-8') as f:
        return json.load(f)


def main():
    site = load_site()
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