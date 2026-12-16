#!/usr/bin/env python3
"""Check every external link / download URL in data/site.json and write data/linkcheck.json."""
import datetime
import json
import os
import re
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_PATH = os.path.join(ROOT, 'data', 'site.json')
OUT_PATH = os.path.join(ROOT, 'data', 'linkcheck.json')
UA = ('Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36')


def collect(site):
    out = []

    def add(name, url):
        url = str(url or '').strip()
        if not re.match(r'^https?://', url, re.I):
            return
        out.append((str(name or url), url))

    for it in site.get('links') or []:
        add(it.get('title'), it.get('href'))
    for it in site.get('apps') or []:
        add(it.get('title'), it.get('href'))
        for m in it.get('mirrors') or []:
            add((it.get('title') or '') + '（备用）', m)
    for it in site.get('resources') or []:
        add(it.get('name'), it.get('file'))
        for m in it.get('mirrors') or []:
            add((it.get('name') or '') + '（备用）', m)
    sp = site.get('sponsor') or {}
    if sp.get('url'):
        add('赞助链接', sp.get('url'))

    seen = set()
    uniq = []
    for name, url in out:
        if url in seen:
            continue
        seen.add(url)
        uniq.append((name, url))
    return uniq


def request(url, method, extra_headers=None):
    headers = {'User-Agent': UA, 'Accept': '*/*'}
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, method=method, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status


def check(url):
    try:
        code = request(url, 'HEAD')
        return int(code), ''
    except urllib.error.HTTPError as e:
        code = e.code
        # Some CDNs reject HEAD (even with 404); retry a tiny GET before declaring failure.
        if code in (400, 403, 404, 405, 501):
            try:
                code2 = request(url, 'GET', {'Range': 'bytes=0-0'})
                return int(code2), ''
            except urllib.error.HTTPError as e2:
                return int(e2.code), ''
            except Exception as e2:  # noqa: BLE001
                return int(code), str(e2)[:200]
        return int(code), ''
    except Exception as e:  # noqa: BLE001
        return 0, type(e).__name__ + ': ' + str(e)[:200]


def main():
    with open(SITE_PATH, encoding='utf-8') as f:
        site = json.load(f)
    targets = collect(site)
    bad = []
    warn = []
    good = 0
    antibot = {403, 429, 567}  # 站点反爬拦截（如酷安 567），不代表链接失效
    for name, url in targets:
        code, err = check(url)
        if 200 <= code < 400:
            good += 1
            print(f'OK   {code}  {url}')
        elif code in antibot:
            warn.append({'name': name, 'url': url, 'status': code, 'error': '站点拦截了自动检查，请用手机点开确认'})
            print(f'WARN {code}  {url}')
        else:
            bad.append({'name': name, 'url': url, 'status': code or 'ERR', 'error': err})
            print('BAD ', code or 'ERR', url, err)
    report = {
        'checkedAt': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'total': len(targets),
        'ok': good,
        'warn': warn,
        'bad': bad,
    }
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(f'checked {len(targets)}, ok {good}, warn {len(warn)}, bad {len(bad)}')


if __name__ == '__main__':
    main()