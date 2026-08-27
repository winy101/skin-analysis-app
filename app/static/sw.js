// Minimal Service Worker – enables offline caching and install prompt
const CACHE_NAME = 'wai-skin-v1';
const urlsToCache = [
  '/',
  '/static/images/logo.png',
  // Add any other critical assets you want to cache
];

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(urlsToCache))
  );
});

self.addEventListener('fetch', event => {
  event.respondWith(
    caches.match(event.request)
      .then(response => response || fetch(event.request))
  );
});