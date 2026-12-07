/* Neon Horizon VR — Service Worker
 * 更新遊戲檔案時，請把 VERSION 改成新的版本字串，使用者就會收到「有新版本」提示。
 */
const VERSION = 'v1.0.0';
const CORE_CACHE = `neon-core-${VERSION}`;
const RUNTIME_CACHE = `neon-runtime-${VERSION}`;

// 必須成功快取的本地檔案（App Shell）
const CORE_ASSETS = [
  './',
  './index.html',
  './manifest.json',
  './icons/icon-192.png',
  './icons/icon-512.png',
  './icons/icon-maskable-192.png',
  './icons/icon-maskable-512.png',
  './icons/apple-touch-icon.png',
  './icons/favicon-32.png',
];

// 盡力預先快取的外部資源（失敗不影響安裝；之後瀏覽時也會自動補快取）
const CDN_ASSETS = [
  'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js',
  'https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&family=Noto+Sans+TC:wght@400;700&display=swap',
];

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const core = await caches.open(CORE_CACHE);
    await core.addAll(CORE_ASSETS);

    const runtime = await caches.open(RUNTIME_CACHE);
    await Promise.all(CDN_ASSETS.map(async (url) => {
      try {
        // 先用 CORS 取得可驗證的回應；不支援時改用 no-cors（opaque）
        let res;
        try { res = await fetch(url, { mode: 'cors' }); }
        catch (_) { res = await fetch(url, { mode: 'no-cors' }); }
        if (res.ok || res.type === 'opaque') await runtime.put(url, res);
      } catch (_) { /* 離線安裝時略過 */ }
    }));
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const keep = [CORE_CACHE, RUNTIME_CACHE];
    const names = await caches.keys();
    await Promise.all(names.filter((n) => n.startsWith('neon-') && !keep.includes(n)).map((n) => caches.delete(n)));
    await self.clients.claim();
  })());
});

// 頁面按下「立即更新」時，讓等待中的新版 SW 接手
self.addEventListener('message', (event) => {
  if (event.data && event.data.type === 'SKIP_WAITING') self.skipWaiting();
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (!['http:', 'https:'].includes(url.protocol)) return;

  // 1) 頁面導航：網路優先，離線時回退到快取的 index.html
  if (req.mode === 'navigate') {
    event.respondWith((async () => {
      try {
        const res = await fetch(req);
        if (res.ok) (await caches.open(CORE_CACHE)).put('./index.html', res.clone());
        return res;
      } catch (_) {
        return (await caches.match('./index.html', { ignoreSearch: true })) || Response.error();
      }
    })());
    return;
  }

  // 2) 同網域靜態檔：先回快取、背景更新（stale-while-revalidate）
  if (url.origin === self.location.origin) {
    event.respondWith((async () => {
      const cached = await caches.match(req, { ignoreSearch: true });
      const refresh = fetch(req).then(async (res) => {
        if (res.ok) (await caches.open(CORE_CACHE)).put(req, res.clone());
        return res;
      }).catch(() => null);
      return cached || (await refresh) || Response.error();
    })());
    return;
  }

  // 3) 外部資源（Three.js、Google Fonts）：快取優先，沒有才連網並存入快取
  event.respondWith((async () => {
    const cached = await caches.match(req);
    if (cached) return cached;
    try {
      const res = await fetch(req);
      if (res.ok || res.type === 'opaque') (await caches.open(RUNTIME_CACHE)).put(req, res.clone());
      return res;
    } catch (_) {
      return Response.error();
    }
  })());
});
