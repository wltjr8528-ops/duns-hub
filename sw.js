const CACHE_NAME = 'duns-hub-v2';
   self.addEventListener('install', () => self.skipWaiting());
   self.addEventListener('activate', (e) => {
     e.waitUntil(
       caches.keys().then((keys) => Promise.all(keys.map((k) => caches.delete(k))))
     );
     self.clients.claim();
   });
   self.addEventListener('fetch', (e) => {
     if (e.request.url.includes('resales.json') || e.request.mode === 'navigate') {
       e.respondWith(fetch(e.request, { cache: 'no-store' }));
       return;
     }
     e.respondWith(fetch(e.request).catch(() => caches.match(e.request)));
   });
