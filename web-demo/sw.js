/* Lets the home-screen Reelcards open with no signal. The page is one file, so this keeps a copy of
   it (and the icons and Google's fonts once they've loaded) and serves that when the network fails.
   Pages are network first, so a new version shows as soon as there's a connection. */
const CACHE = "reelcards-v4";
const FILES = ["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./icons/icon-512.png", "./icons/apple-touch-icon.png"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  const fonts = url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com";
  if (url.origin !== location.origin && !fonts) return;
  if (req.mode === "navigate") {
    // a page: the newest when online, the saved copy when not (whatever the query string). Each page is kept under its
    // own name, so opening the Feed or the privacy page doesn't replace the app's copy.
    const page = /\/(index\.html)?$/.test(url.pathname) ? "./index.html" : url.pathname;
    e.respondWith(fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(page, copy)); }
      return res;
    }).catch(() => caches.match(page).then(hit => hit || caches.match("./index.html"))));
    return;
  }
  if (url.origin === location.origin && url.pathname.endsWith("/videos.json")) {
    // the day's video list (tools/fetch-videos.py): the newest when online, the saved one when not
    e.respondWith(fetch(req).then(res => {
      if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put("./videos.json", copy)); }
      return res;
    }).catch(() => caches.match("./videos.json")));
    return;
  }
  // everything else (icons, fonts): the saved copy, or fetch and save it
  e.respondWith(caches.match(req).then(hit => hit || fetch(req).then(res => {
    if (res.ok || res.type === "opaque") { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
    return res;
  })));
});
