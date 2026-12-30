/* 가냥이 키우기 · Service Worker (v1.1.3)
 * 화면(HTML)은 네트워크 우선(network-first) — 새 버전이 올라오면 한 번만 열어도 최신 HTML 을 받는다.
 * 지도·아이콘 등 정적 자산은 캐시 우선 + 백그라운드 갱신(stale-while-revalidate) · 오프라인에서도 그대로 열림.
 * 새 SW 는 skipWaiting() + clients.claim() 으로 바로 제어를 넘겨받고, 앱의 controllerchange 리스너가 한 번만 자동 새로고침한다.
 * 캐시 이름: unifl-v1.1.3  (배포 때 VERSION 과 함께 올려 주세요)
 */
var CACHE = 'unifl-v1.1.3';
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

  /* v1.1.0: 화면(HTML) 열기는 네트워크 우선 — 온라인이면 항상 최신 index.html 을 받아 캐시에 넣고,
     오프라인이면 캐시로 연다. (예전의 캐시 우선은 새 배포 후에도 옛 화면이 먼저 보였다) */
  if (req.mode === 'navigate') {
    event.respondWith(
      caches.open(CACHE).then(function (cache) {
        return fetch(req).then(function (res) {
          if (res && res.ok) cache.put('index.html', res.clone());
          return res;
        }).catch(function () {
          return cache.match('index.html').then(function (cached) {
            return cached || new Response('', { status: 504, statusText: 'offline' });
          });
        });
      })
    );
    return;
  }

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
          return new Response('', { status: 504, statusText: 'offline' });
        });
      });
    })
  );
});
