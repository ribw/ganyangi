/* 가냥이 키우기 · Service Worker
 * 캐시 우선 + 백그라운드 갱신(stale-while-revalidate) · 오프라인에서도 지도·앱이 그대로 열려요.
 * 캐시 이름: unifl-v1.0.0  (배포 때 VERSION 과 함께 올려 주세요)
 */
var CACHE = 'unifl-v1.0.0';
var PRECACHE = [
  './',
  'index.html',
  'manifest.json',
  'data/kr-sigungu.js',
  'data/world-countries.js',
  'icon.svg',
  'icon-180.png',
  'icon-192.png',
  'icon-512.png',
  'icon-512-maskable.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE).then(function (cache) {
      /* 핵심 자산(앱 셸) 프리캐시 — 하나라도 실패하면 설치를 거부한다 */
      return cache.addAll(PRECACHE);
    }).then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k.indexOf('unifl-') === 0 && k !== CACHE; })
        .map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url;
  try { url = new URL(req.url); } catch (e) { return; }
  if (url.origin !== self.location.origin) return; /* Apps Script·Drive 등 외부 요청은 건드리지 않는다 */

  event.respondWith(
    caches.open(CACHE).then(function (cache) {
      return cache.match(req, { ignoreSearch: true }).then(function (cached) {
        /* 캐시 우선: 있으면 바로 응답하고, 뒤에서 조용히 새 버전을 받아 캐시를 갱신한다 */
        var network = fetch(req).then(function (res) {
          if (res && res.ok) cache.put(req, res.clone());
          return res;
        }).catch(function () { return null; });
        if (cached) { event.waitUntil(network); return cached; }
        return network.then(function (res) {
          if (res) return res;
          if (req.mode === 'navigate') return cache.match('index.html');
          return new Response('', { status: 504, statusText: 'offline' });
        });
      });
    })
  );
});
