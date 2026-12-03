// Teman Mama service worker (3 Dec 2026). It is here so phones (Samsung Internet, Chrome) can add the site to the
// home screen as an app. It CACHES NOTHING: every page and file comes fresh from the network, so nobody gets stuck on an
// old version. The only thing it adds: if a page can't load because the phone is offline, it shows a short note.
self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.clients.claim()); });
self.addEventListener("fetch", function (e) {
  if (e.request.mode !== "navigate") return;   // pictures, data, scripts: untouched
  e.respondWith(fetch(e.request).catch(function () {
    return new Response(
      '<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">' +
      '<title>Teman Mama</title></head><body style="font-family:system-ui,sans-serif;background:#fbf8f6;color:#2b2230;' +
      'margin:0;padding:48px 24px;text-align:center"><p style="font-size:2.4rem;margin:0">&#128246;</p>' +
      '<h1 style="font-size:1.3rem">Tiada sambungan internet</h1><p>Semak data atau Wi-Fi anda, kemudian cuba lagi.</p>' +
      '<p style="color:#6f6475">No internet connection - check your data or Wi-Fi, then try again.</p>' +
      '<p><a href="" style="color:#b8325e;font-weight:700">Cuba lagi / Try again</a></p></body></html>',
      { headers: { "Content-Type": "text/html; charset=utf-8" } });
  }));
});
