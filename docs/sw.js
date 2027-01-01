// Kamu Personel Rehberi - Service Worker (Push & Cache API v6)
const CACHE_NAME = 'kamu-rehber-v7';

const NETWORK_FIRST_PATHS = new Set([
  '/data/jobs.json',
  '/data/editorial_news.json'
]);

const SWR_EXACT_PATHS = new Set([
  '/data/osym_codes.json',
  '/data/historical_placements.json',
  '/data/career_rules_v2.json'
]);

const SWR_PREFIXES = [
  '/assets/css/',
  '/assets/js/'
];

function isStaleWhileRevalidatePath(pathname) {
  if (SWR_EXACT_PATHS.has(pathname)) return true;
  for (let i = 0; i < SWR_PREFIXES.length; i++) {
    if (pathname.startsWith(SWR_PREFIXES[i])) return true;
  }
  return false;
}

async function networkFirstWithCache(request) {
  const cache = await caches.open(CACHE_NAME);
  try {
    const networkResponse = await fetch(request);
    if (networkResponse && networkResponse.ok && networkResponse.type === 'basic') {
      cache.put(request, networkResponse.clone()).catch(() => {});
    }
    return networkResponse;
  } catch (err) {
    const cached = await cache.match(request);
    if (cached) return cached;
    throw err;
  }
}

async function staleWhileRevalidate(request, event) {
  const cache = await caches.open(CACHE_NAME);
  const cached = await cache.match(request);
  const networkPromise = fetch(request).then((networkResponse) => {
    if (networkResponse && networkResponse.ok && networkResponse.type === 'basic') {
      cache.put(request, networkResponse.clone()).catch(() => {});
    }
    return networkResponse;
  });

  if (cached) {
    if (event && typeof event.waitUntil === 'function') {
      event.waitUntil(networkPromise.catch(() => {}));
    } else {
      networkPromise.catch(() => {});
    }
    return cached;
  }
  return networkPromise;
}

self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys
        .filter((key) => key !== CACHE_NAME)
        .map((key) => caches.delete(key))
    )).then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const req = event.request;
  if (!req || req.method !== 'GET') return;

  let url;
  try {
    url = new URL(req.url);
  } catch (e) {
    return;
  }

  // Cross-origin Supabase / Firebase / Google AdSense isteklerine kesinlikle dokunma
  if (url.origin !== self.location.origin) return;

  if (NETWORK_FIRST_PATHS.has(url.pathname)) {
    event.respondWith(networkFirstWithCache(req));
    return;
  }

  if (isStaleWhileRevalidatePath(url.pathname)) {
    event.respondWith(staleWhileRevalidate(req, event));
  }
});

// Bildirime tıklandığında ilgili ilanı veya ana sayfayı aç
self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  const targetUrl = event.notification.data && event.notification.data.url
    ? event.notification.data.url
    : '/';

  event.waitUntil(
    clients.matchAll({ type: 'window', includeUncontrolled: true }).then((windowClients) => {
      for (let client of windowClients) {
        if (client.url === targetUrl && 'focus' in client) {
          return client.focus();
        }
      }
      if (clients.openWindow) {
        return clients.openWindow(targetUrl);
      }
    })
  );
});

// Sunucudan veya arka plandan gelebilecek Push bildirimleri için dinleyici
self.addEventListener('push', (event) => {
  let data = {
    title: 'Kamu Personel Rehberi',
    body: 'Yeni bir kamu alım ilanı yayımlandı!',
    url: '/',
    icon: '/assets/img/favicon-192x192.png?v=2027'
  };

  if (event.data) {
    try {
      data = Object.assign(data, event.data.json());
    } catch (e) {
      data.body = event.data.text();
    }
  }

  const options = {
    body: data.body,
    icon: data.icon || '/assets/img/favicon-192x192.png?v=2027',
    badge: '/favicon.ico?v=2027',
    vibrate: [100, 50, 100],
    data: {
      url: data.url || '/'
    }
  };

  event.waitUntil(
    self.registration.showNotification(data.title, options)
  );
});
