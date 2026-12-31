/*
 * psymap service worker: lets the installed app (or a bookmarked tab) work
 * without network, for instance in a hospital basement with no signal.
 *
 * Registered by page.js registerServiceWorker (called from app.js and
 * print.js). It lives at the root of web/ because a service worker only
 * controls the pages under its own folder.
 *
 * Strategy: network first, cache as fallback, for same-origin GET requests.
 * - Online, every file comes from the server exactly as without a service
 *   worker (the server's "Cache-Control: no-cache" revalidation still
 *   applies), and each good response refreshes the stored copy. So a new
 *   data.jsonl or app.js is seen at the next load, with no cache version to
 *   bump: stale data would be worse than no data for a sectorisation tool.
 * - Offline, the last copy seen is served. The footer still shows the date
 *   of the guides, so the page never pretends to be fresher than it is.
 * A "cache first" strategy would be faster but would show the previous
 * version until a second reload, which is how users end up with old
 * sectors after an update.
 *
 * Cross-origin requests (umami analytics, BAN geocoder behind "Vérifier
 * l'adresse", Psycom PDF links) are not intercepted at all: they need the
 * network anyway, and caching them would store third-party responses.
 */

// Only changes if the stored layout changes; old caches are deleted on
// activate. Data freshness does not depend on it (see strategy above).
const CACHE = "psymap-v1";

// Everything both pages need to start offline. cache.addAll fails the whole
// install if one file is missing, which is wanted: a half-filled cache would
// break offline use silently. tests/test_pwa.py checks every entry exists.
// france.jsonl (the ANAP departments, about 6 MB) is left out on purpose:
// only the experimental "Toute la France" zone fetches it (app.js
// ensureFrance), so precaching it would make every install download it.
// Once fetched it is stored by networkFirst like any other file, so that
// zone works offline too after one online use. streets-idf.jsonl (the
// street list of the search, 2.4 MB) is left out for the same reason: the
// search works without it (app.js ensureStreets), and networkFirst stores
// it at its first fetch, a few seconds after the first visit.
const PRECACHE = [
  "./",
  "print.html",
  "app.js",
  "results.js",
  "kind-filter.js",
  "selection.js",
  "autocomplete.js",
  "common.js",
  "page.js",
  "changelog.js",
  "searchbox.js",
  "search.js",
  "streets.js",
  "idf-streets.js",
  "structure-search.js",
  "print.js",
  "theme.js",
  "logger.js",
  "error-banner.js",
  "debug.js",
  "style.css",
  "data.jsonl",
  "manifest.webmanifest",
  "icons/icon.svg",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/apple-touch-icon.png",
  "vendor/atkinson-hyperlegible-next/latin-normal.woff2",
  "vendor/atkinson-hyperlegible-next/latin-ext-normal.woff2",
];

// Files that may legitimately be absent: site-config.js only exists when
// the host serves it (see README, "Variables d'environnement"). Added one by
// one, ignoring failures, so its absence does not block the install.
const OPTIONAL = ["site-config.js"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then(async (cache) => {
      await cache.addAll(PRECACHE);
      await Promise.all(OPTIONAL.map((url) => cache.add(url).catch(() => {})));
    }),
  );
  // Take over at once instead of waiting for every psymap tab to close:
  // the strategy is network first, so an old page and a new worker agree.
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    (async () => {
      const names = await caches.keys();
      await Promise.all(names.filter((n) => n !== CACHE).map((n) => caches.delete(n)));
      await self.clients.claim();
    })(),
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET" || new URL(req.url).origin !== self.location.origin) return;
  // fetch(url, {cache: "no-store"}) asks for the network only (common.js
  // watchForUpdates reading the deployed version): offline it must fail,
  // not get the cached copy, so the page simply keeps running.
  if (req.cache === "no-store") return;
  event.respondWith(networkFirst(req));
});

/**
 * Fetch from the network and store a copy; on network failure answer from
 * the cache.
 * @param {Request} req same-origin GET request
 * @returns {Promise<Response>}
 */
async function networkFirst(req) {
  const cache = await caches.open(CACHE);
  try {
    const resp = await fetch(req);
    // Only full successful answers: a 404 or a 206 partial would replace a
    // good copy with an unusable one.
    if (resp.status === 200) cache.put(req, resp.clone());
    return resp;
  } catch (err) {
    // ignoreSearch: the pages use the fragment (#q=, #s=), which is never
    // sent, but a query string added by a link should not defeat the cache.
    const hit = await cache.match(req, { ignoreSearch: true });
    if (hit) return hit;
    // Any page of the app (a deep link like "index.html") falls back to the
    // stored search page rather than the browser's offline error.
    if (req.mode === "navigate") {
      const home = await cache.match("./");
      if (home) return home;
    }
    throw err;
  }
}
