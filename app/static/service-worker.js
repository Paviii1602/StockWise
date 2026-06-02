// StockWise PWA - Service Worker
// Handles caching and offline capability

const CACHE_NAME = 'stockwise-v1';
const STATIC_CACHE_NAME = 'stockwise-static-v1';

// Static assets to pre-cache (app shell)
const STATIC_ASSETS = [
    '/static/css/styles.css',
    '/static/css/components.css',
    '/static/css/mobile.css',
    '/static/js/main.js',
    '/static/icons/icon-192x192.png',
    '/static/icons/icon-512x512.png',
    '/static/manifest.json'
];

// Pages that work offline (show cached version)
const OFFLINE_FALLBACK = '/login';

// =====================
// INSTALL EVENT
// Pre-cache all static assets
// =====================
self.addEventListener('install', (event) => {
    console.log('[SW] Installing StockWise Service Worker...');
    event.waitUntil(
        caches.open(STATIC_CACHE_NAME)
            .then((cache) => {
                console.log('[SW] Pre-caching static assets');
                return cache.addAll(STATIC_ASSETS);
            })
            .then(() => self.skipWaiting())
            .catch((err) => console.warn('[SW] Pre-cache failed:', err))
    );
});

// =====================
// ACTIVATE EVENT
// Clean up old caches
// =====================
self.addEventListener('activate', (event) => {
    console.log('[SW] Activating new Service Worker...');
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames
                    .filter((name) => name !== CACHE_NAME && name !== STATIC_CACHE_NAME)
                    .map((name) => {
                        console.log('[SW] Deleting old cache:', name);
                        return caches.delete(name);
                    })
            );
        }).then(() => self.clients.claim())
    );
});

// =====================
// FETCH EVENT
// Cache strategy: Network First for HTML (fresh data), 
//                 Cache First for static assets (fast load)
// =====================
self.addEventListener('fetch', (event) => {
    const { request } = event;
    const url = new URL(request.url);

    // Skip non-GET requests (POST/forms must always go to server)
    if (request.method !== 'GET') return;

    // Skip cross-origin requests (CDN, Google Fonts, etc.)
    if (url.origin !== location.origin) return;

    // Strategy 1: Static assets — Cache First
    if (
        url.pathname.startsWith('/static/css/') ||
        url.pathname.startsWith('/static/js/') ||
        url.pathname.startsWith('/static/icons/') ||
        url.pathname.startsWith('/static/manifest.json')
    ) {
        event.respondWith(
            caches.match(request).then((cachedResponse) => {
                return cachedResponse || fetch(request).then((networkResponse) => {
                    return caches.open(STATIC_CACHE_NAME).then((cache) => {
                        cache.put(request, networkResponse.clone());
                        return networkResponse;
                    });
                });
            })
        );
        return;
    }

    // Strategy 2: HTML Pages — Network First, fallback to cache
    event.respondWith(
        fetch(request)
            .then((networkResponse) => {
                // Cache successful page responses
                if (networkResponse.status === 200) {
                    const cloned = networkResponse.clone();
                    caches.open(CACHE_NAME).then((cache) => {
                        cache.put(request, cloned);
                    });
                }
                return networkResponse;
            })
            .catch(() => {
                // Offline: try to serve from cache
                return caches.match(request).then((cachedResponse) => {
                    return cachedResponse || caches.match(OFFLINE_FALLBACK);
                });
            })
    );
});

// =====================
// PUSH NOTIFICATIONS (future-ready)
// =====================
self.addEventListener('push', (event) => {
    const data = event.data ? event.data.json() : {};
    const title = data.title || 'StockWise Alert';
    const options = {
        body: data.body || 'You have a new notification.',
        icon: '/static/icons/icon-192x192.png',
        badge: '/static/icons/icon-192x192.png',
        vibrate: [200, 100, 200],
        data: { url: data.url || '/' }
    };
    event.waitUntil(self.registration.showNotification(title, options));
});

self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    event.waitUntil(
        clients.openWindow(event.notification.data.url || '/')
    );
});
