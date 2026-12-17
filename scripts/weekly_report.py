#!/usr/bin/env python3
"""Build the weekly report from the private Worker stats API (Durable Object counters)."""
import datetime
import json
import os
import smtplib
import time
import urllib.error
import urllib.parse
import urllib.request
from email.header import Header
from email.mime.text import MIMEText

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE_PATH = os.path.join(ROOT, 'data', 'site.json')
OUT_PATH = os.path.join(ROOT, 'data', 'weekly.json')
API_BASE = os.environ.get('REPORT_API_BASE', 'https://lingliong-auth.pages.dev').rstrip('/')
REPORT_SECRET = os.environ.get('LINGLIONG_STATS_SECRET', '').strip()
TZ = datetime.timezone(datetime.timedelta(hours=8))
B36 = '0123456789abcdefghijklmnopqrstuvwxyz'


def base36(n):
    n = int(n)
    if n == 0:
        return '0'
    s = ''
    while n > 0:
        n, r = divmod(n, 36)
        s = B36[r] + s
    return s


def item_key(it):
    if it.get('id'):
        return 'dl-' + str(it['id'])
    text = str(it.get('href') or it.get('file') or '') + '|' + str(it.get('title') or it.get('name') or '')
    h = 5381
    for ch in text:
        h = ((h << 5) + h + ord(ch)) & 0xFFFFFFFF
    return 'dl-h' + base36(h)


def report_get(path):
    if not REPORT_SECRET:
        raise RuntimeError('LINGLIONG_STATS_SECRET is not configured')
    req = urllib.request.Request(
        API_BASE + path,
        headers={'User-Agent': 'lingliong-weekly/1.0', 'X-Stats-Secret': REPORT_SECRET},
    )
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode('utf-8'))


def load_site():
    try:
        site = report_get('/api/_report/site')
        if isinstance(site, dict) and site.get('profile'):
            return site
    except Exception:  # noqa: BLE001
        if os.path.exists(SITE_PATH):
            with open(SITE_PATH, encoding='utf-8') as f:
                return json.load(f)
        raise
    if os.path.exists(SITE_PATH):
        with open(SITE_PATH, encoding='utf-8') as f:
            return json.load(f)
    return {}


def stat_get(key):
    try:
        j = report_get('/api/_report/stat?key=' + urllib.parse.quote(key, safe=''))
        if isinstance(j, dict) and j.get('ok'):
            return int(j.get('value') or 0)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return 0
    except Exception:  # noqa: BLE001
        return None
    return None


def build_report():
    site = load_site()
    now = datetime.datetime.now(TZ)
    today = now.date()
    week_start = today - datetime.timedelta(days=today.weekday() + 7)
    daily = []
    for i in range(7):
        d = week_start + datetime.timedelta(days=i)
        key = 'd-' + d.strftime('%Y%m%d')
        v = stat_get(key)
        daily.append({'date': d.isoformat(), 'count': int(v or 0)})
    visits_total = sum(x['count'] for x in daily)
    cumulative = stat_get('visits')
    time.sleep(0.25)

    items = []
    for r in site.get('resources') or []:
        items.append({'name': r.get('name') or '未命名资源', 'type': '资源', 'key': item_key(r)})
    for a in site.get('apps') or []:
        items.append({'name': a.get('title') or '未命名应用', 'type': '应用', 'key': item_key(a)})
    downloads = []
    for it in items:
        v = stat_get(it['key'])
        downloads.append({'name': it['name'], 'type': it['type'], 'count': int(v or 0)})
    downloads.sort(key=lambda x: x['count'], reverse=True)

    return {
        'generatedAt': now.isoformat(timespec='seconds'),
        'weekStart': week_start.isoformat(),
        'weekEnd': (week_start + datetime.timedelta(days=6)).isoformat(),
        'visitsTotal': visits_total,
        'cumulative': cumulative,
        'daily': daily,
        'downloadsTotal': sum(x['count'] for x in downloads),
        'downloads': downloads,
    }


def maybe_send_mail(report):
    user = os.environ.get('SMTP_USER', '').strip()
    pwd = os.environ.get('SMTP_PASS', '').strip()
    to_addr = os.environ.get('MAIL_TO', '').strip()
    if not (user and pwd and to_addr):
        print('mail config not set; skipping email')
        return
    host = os.environ.get('SMTP_HOST', '').strip() or 'smtp.qq.com'
    lines = [
        f"统计周期：{report['weekStart']} ~ {report['weekEnd']}",
        f"上周访问：{report['visitsTotal']} 次（累计 {report['cumulative'] if report['cumulative'] is not None else '—'}）",
        f"下载总次数：{report['downloadsTotal']} 次",
        '',
        '每日访问：',
    ]
    lines += [f"  {d['date']}  {d['count']} 次" for d in report['daily']]
    lines += ['', '下载排行：']
    lines += [f"  {i + 1}. {x['name']}（{x['type']}） {x['count']} 次" for i, x in enumerate(report['downloads'][:10])] or ['  暂无']
    msg = MIMEText('\n'.join(lines), 'plain', 'utf-8')
    msg['Subject'] = Header(f"lingliong.loc.cc 周报 {report['weekStart']} ~ {report['weekEnd']}", 'utf-8')
    msg['From'] = user
    msg['To'] = to_addr
    try:
        with smtplib.SMTP_SSL(host, 465, timeout=20) as s:
            s.login(user, pwd)
            s.sendmail(user, [x.strip() for x in to_addr.split(',') if x.strip()], msg.as_string())
        print('weekly mail sent to', to_addr)
    except Exception as e:  # noqa: BLE001
        print('mail send failed:', type(e).__name__, e)


def main():
    report = build_report()
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print('weekly report written:', report['weekStart'], '~', report['weekEnd'], 'visits', report['visitsTotal'])
    maybe_send_mail(report)


if __name__ == '__main__':
    main()