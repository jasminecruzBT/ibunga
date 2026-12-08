"""Build the "we moved" pages for the OLD address (https://jasminecruzbt.github.io/teman-mama).

Why: on 8 Dec 2026 Teman Mama became Ibunga at https://ibunga.my. Phones keep saved data (due date, baby log, lists...)
per web address, so a plain redirect would leave every mother's data behind on the old address. Instead, every old page
is replaced by a tiny page that reads her own saved data (localStorage keys starting with tm_) on her phone, packs it into
the # part of the link (never sent to any server), and sends her to the same page on ibunga.my. app.js there (moveIn)
copies in whatever that phone doesn't have yet and reloads.

These pages are published from the separate `teman-mama` repo (the real site now lives in the `ibunga` repo, which owns
the ibunga.my address). Run after `python build.py`:

    python moved/build_moved.py <output folder>

It writes one page per page of ./site (same path), a 404.html for anything else, a sw.js that removes the old service
worker, and the GitHub Pages workflow. Then commit the output folder to the teman-mama repo.
"""
import html
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(os.path.dirname(HERE), "site")
NEW = os.environ.get("MOVED_NEW", "https://ibunga.my")   # MOVED_NEW only for local tests
OLD_PREFIX = "/teman-mama"

# Runs on the old address. Keep it small and old-browser safe (no arrow functions).
HANDOVER_JS = """(function () {
  var NEW = "%s", P = "%s";
  var path = location.pathname;
  if (path.indexOf(P) === 0) path = path.slice(P.length);
  if (!path) path = "/";
  var target = NEW + path + location.search, anchor = location.hash.replace(/^#/, "");
  function go(payload) {
    location.replace(target + "#tm-move=" + payload + (anchor ? "&a=" + encodeURIComponent(anchor) : ""));
  }
  function b64(bytes) {
    var s = "";
    for (var i = 0; i < bytes.length; i += 32768) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 32768));
    return btoa(s).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
  }
  var data = {}, n = 0;
  try {
    for (var i = 0; i < localStorage.length; i++) {
      var k = localStorage.key(i);
      if (/^tm_/.test(k)) { data[k] = localStorage.getItem(k); n++; }
    }
  } catch (e) { /* storage blocked: go without data */ }
  // the old front page goes straight to her language (the new front page can't see her saved language yet)
  if (path === "/" && /^(en|ms)$/.test(data.tm_lang || "")) target = NEW + "/" + data.tm_lang + "/index.html" + location.search;
  if (!n) { go(""); return; }
  try {
    var raw = new TextEncoder().encode(JSON.stringify(data));
    if (window.CompressionStream) {
      new Response(new Blob([raw]).stream().pipeThrough(new CompressionStream("gzip"))).arrayBuffer()
        .then(function (buf) { go("z" + b64(new Uint8Array(buf))); }, function () { go("j" + b64(raw)); });
    } else go("j" + b64(raw));
  } catch (e) { go(""); }
})();""" % (NEW, OLD_PREFIX)

PAGE = """<!doctype html>
<html lang="ms">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ibunga (dahulu Teman Mama)</title>
{canon}<noscript><meta http-equiv="refresh" content="0;url={url}"></noscript>
<script>{js}</script>
<style>body{{font-family:system-ui,-apple-system,sans-serif;background:#fbf8f6;color:#2b2230;margin:0;padding:56px 24px;text-align:center;line-height:1.5}}
a{{color:#b8325e;font-weight:700}}p{{margin:0 0 10px}}.s{{color:#6f6475;font-size:.95rem}}</style>
</head>
<body>
<p style="font-size:2.2rem;margin:0 0 8px">🌸</p>
<p>Teman Mama kini <b>ibunga</b>. Membawa anda ke <a href="{url}">ibunga.my</a>...</p>
<p class="s" lang="en">Teman Mama is now <b>ibunga</b>. Taking you to <a href="{url}">ibunga.my</a>...</p>
</body>
</html>
"""

# Replaces the old service worker (it only showed an offline note) and removes itself.
SW = """// The old Teman Mama address. Ibunga lives at https://ibunga.my now; this removes the old service worker.
self.addEventListener("install", function () { self.skipWaiting(); });
self.addEventListener("activate", function (e) { e.waitUntil(self.registration.unregister()); });
"""

WORKFLOW = """name: Publish the "we moved" pages
# The real site is the `ibunga` repo (https://ibunga.my). This repo only serves the old address
# https://jasminecruzbt.github.io/teman-mama, handing visitors and their saved data over to ibunga.my.
on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v4
      - uses: actions/upload-pages-artifact@v3
        with:
          path: site
      - id: deployment
        uses: actions/deploy-pages@v4
"""

README = """# Teman Mama has moved: it is now Ibunga - https://ibunga.my

This repo only serves the old address https://jasminecruzbt.github.io/teman-mama. Every old page reads the visitor's
own saved data on her phone, carries it in the # part of the link (never sent to a server) and opens the same page on
ibunga.my, where it is copied in. The site's code now lives in the `ibunga` repo (`moved/build_moved.py` builds this).
"""


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def main(out):
    if not os.path.isdir(SITE):
        sys.exit("Run python build.py first (no ./site folder).")
    pages = 0
    for root, _dirs, files in os.walk(SITE):
        for name in files:
            if not name.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(root, name), SITE).replace(os.sep, "/")
            if rel.startswith("google") and rel.endswith(".html"):
                continue   # search-console check file: not a page
            url = NEW + "/" + ("" if rel == "index.html" else rel[:-len("index.html")] if rel.endswith("/index.html") else rel)
            canon = f'<link rel="canonical" href="{html.escape(url)}">\n'
            write(os.path.join(out, "site", *rel.split("/")), PAGE.format(canon=canon, url=html.escape(url), js=HANDOVER_JS))
            pages += 1
    write(os.path.join(out, "site", "404.html"), PAGE.format(canon="", url=NEW + "/", js=HANDOVER_JS))
    write(os.path.join(out, "site", "sw.js"), SW)
    write(os.path.join(out, "site", ".nojekyll"), "")
    write(os.path.join(out, ".github", "workflows", "deploy.yml"), WORKFLOW)
    write(os.path.join(out, "README.md"), README)
    print(f"wrote {pages} hand-over pages + 404.html into {out}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
