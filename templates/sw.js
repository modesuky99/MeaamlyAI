const CACHE_NAME = 'meaamly-ai-v{{ APP_VERSION }}';
const STATIC_CACHE = 'meaamly-static-v{{ APP_VERSION }}';

self.addEventListener('install', function(event) {
  self.skipWaiting();
  event.waitUntil(
    caches.open(STATIC_CACHE).then(function(cache) {
      return cache.addAll([
        '/static/css/style.css',
        '/static/js/main.js',
        '/static/images/meaamly.png',
        '/static/logo.svg'
      ]);
    })
  );
});

self.addEventListener('activate', function(event) {
  event.waitUntil(
    caches.keys().then(function(keys) {
      return Promise.all(
        keys.filter(function(k) { return k !== STATIC_CACHE && k !== CACHE_NAME; }).map(function(k) { return caches.delete(k); })
      );
    }).then(function() { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function(event) {
  var url = new URL(event.request.url);
  // API and HTML pages: network only (never cache)
  if (url.pathname.startsWith('/api/') || url.pathname === '/' || url.pathname === '/index.html') {
    event.respondWith(
      fetch(event.request)['catch'](function() {
        return new Response(JSON.stringify({ error: 'offline' }), {
          headers: { 'Content-Type': 'application/json' }
        });
      })
    );
    return;
  }
  // Static files: cache first, update from network
  event.respondWith(
    caches.match(event.request).then(function(cached) {
      var fetchPromise = fetch(event.request).then(function(response) {
        if (response.ok && url.protocol === 'http:') {
          var clone = response.clone();
          caches.open(STATIC_CACHE).then(function(cache) { cache.put(event.request, clone); });
        }
        return response;
      })['catch'](function() { return cached; });
      return cached || fetchPromise;
    })
  );
});
