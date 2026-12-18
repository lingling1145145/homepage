/* 首页离线/弱网兜底：仅作用于 GitHub Pages 主域，缓存页面外壳，GitHub 慢或 503 时直接返回上次成功版本 */
var SHELL_CACHE = 'lingliong-shell-v1';
self.addEventListener('install', function (e) {
  self.skipWaiting();
});
self.addEventListener('activate', function (e) {
  e.waitUntil(self.clients.claim());
});
self.addEventListener('fetch', function (e) {
  var req = e.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return;
  if (req.mode !== 'navigate') return;
  var path = url.pathname;
  if (path === '/') path = '/index.html';
  else if (path.charAt(path.length - 1) === '/') path += 'index.html';
  if (!/^\/(index\.html|about\.html|blog\/(index|post)\.html)$/.test(path) && !/^\/blog\/posts\/[A-Za-z0-9_-]+\.html$/.test(path)) return;
  var key = url.origin + path;
  e.respondWith((async function () {
    var cache = await caches.open(SHELL_CACHE);
    var cached = await cache.match(key);
    if (cached) {
      e.waitUntil(fetch(req).then(function (res) {
        if (res && res.status === 200) cache.put(key, res.clone());
      }).catch(function () {}));
      return cached;
    }
    try {
      var res = await fetch(req);
      if (res && res.status === 200) cache.put(key, res.clone());
      return res;
    } catch (err) {
      return new Response('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>网络开小差了</title><body style="font-family:system-ui;background:#060a18;color:#eaf0ff;text-align:center;padding:60px 24px"><h2>网络开小差了</h2><p style="color:#8f9bc4">页面暂时无法连接，请稍后刷新重试。</p></body>', { status: 503, headers: { 'Content-Type': 'text/html; charset=utf-8' } });
    }
  })());
});
