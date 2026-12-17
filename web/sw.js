/* Service worker: makes the app installable and usable offline.
 *
 * - App files (same origin): network first, so updates arrive right away;
 *   falls back to the cached copy when offline.
 * - Versioned libraries from CDNs (stlite, Pyodide, Python wheels):
 *   cache first, because a given version never changes.
 *
 * __BUILD_ID__ and __PRECACHE__ are filled in by scripts/build_web.py.
 */
const BUILD_ID = "__BUILD_ID__";
const APP_CACHE = `app-${BUILD_ID}`;
const LIB_CACHE = "libs-v1";
const PRECACHE = __PRECACHE__;
const LIB_HOSTS = ["cdn.jsdelivr.net", "files.pythonhosted.org", "pypi.org"];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(APP_CACHE).then((cache) => cache.addAll(PRECACHE)));
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key.startsWith("app-") && key !== APP_CACHE)
          .map((key) => caches.delete(key)),
      ),
    ).then(() => self.clients.claim()),
  );
});

async function networkFirst(request) {
  const cache = await caches.open(APP_CACHE);
  try {
    const response = await fetch(request);
    if (response.ok) cache.put(request, response.clone());
    return response;
  } catch (error) {
    const cached = await cache.match(request, { ignoreSearch: true });
    if (cached) return cached;
    if (request.mode === "navigate") {
      const shell = await cache.match("./index.html");
      if (shell) return shell;
    }
    throw error;
  }
}

async function cacheFirst(request) {
  const cache = await caches.open(LIB_CACHE);
  const cached = await cache.match(request);
  if (cached) return cached;
  const response = await fetch(request);
  if (response.ok || response.type === "opaque") cache.put(request, response.clone());
  return response;
}

self.addEventListener("fetch", (event) => {
  const { request } = event;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin === self.location.origin) {
    event.respondWith(networkFirst(request));
  } else if (LIB_HOSTS.includes(url.hostname)) {
    event.respondWith(cacheFirst(request));
  }
});
