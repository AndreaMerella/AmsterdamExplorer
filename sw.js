// Amsterdam Adventure — offline service worker
//
// The app is one HTML file plus its fonts, icons and artwork, so caching those is
// enough to run everything with no signal. But the page must be fetched network-first:
// a cache-first document never updates, and players sit on an old build
// forever without knowing it. Network-first keeps them current when they
// have signal, and the cache still carries them when they do not.
const CACHE = 'ams-adventure-v13';
// Recordings carry their own version in the address, so they survive a new release
const VOICES = 'ams-voices';
const ASSETS = ['./', './index.html', './manifest.json',
  './fonts/fredoka.woff2', './fonts/bangers.woff2', './fonts/caveat.woff2',
  './icons/icon-192.png', './icons/apple-touch-icon.png',
  ...['hero', 'hero-wide', 'skyline', 'map', 'centrum', 'canals', 'jordaan', 'museums', 'parks', 'depijp', 'noord'].map((n) => `./art/${n}.webp`)];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ASSETS))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys.filter((k) => k !== CACHE && k !== VOICES).map((k) => caches.delete(k))
      ))
      .then(() => self.clients.claim())
  );
});

// Is this a request for the app page itself?
function isPage(req) {
  return req.mode === 'navigate'
      || (req.destination === 'document')
      || req.url.endsWith('/')
      || req.url.endsWith('/index.html');
}

// The schools page and Kevin's page, which are not the app
function isPageOfItsOwn(req) {
  return /\/(schools|kevin)\//.test(new URL(req.url).pathname);
}

self.addEventListener('fetch', (e) => {
  if (e.request.method !== 'GET') return;

  if (isPage(e.request)) {
    // Network first: always try for the latest build, fall back when offline
    e.respondWith(
      fetch(e.request)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            // Only the app itself is the offline page; schools/ and kevin/ keep their own copy
            caches.open(CACHE).then((c) => c.put(isPageOfItsOwn(e.request) ? e.request : './index.html', copy));
          }
          return res;
        })
        .catch(() => caches.match(isPageOfItsOwn(e.request) ? e.request : './index.html')
          .then((r) => r || caches.match('./index.html')).then((r) => r || caches.match('./')))
    );
    return;
  }

  // Everything else (fonts, icons) can come from cache first
  e.respondWith(
    caches.match(e.request).then((cached) => {
      if (cached) return cached;
      return fetch(e.request)
        .then((res) => {
          if (res.ok && e.request.url.startsWith(self.location.origin)) {
            const copy = res.clone();
            caches.open(e.request.url.includes('/voice/') ? VOICES : CACHE).then((c) => c.put(e.request, copy));
          }
          return res;
        })
        .catch(() => cached);
    })
  );
});
