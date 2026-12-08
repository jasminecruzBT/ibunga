"""Makes every ibunga logo file from one drawing (logo B3 "Pelukan": mum hugging baby inside a flower, baby's head in
yellow as the flower's centre - owner picked it 8 Dec 2026).

Run from the repo root:  python brand/make_logo.py   (needs: pip install playwright pillow; playwright install chromium)

Writes:
  brand/ibunga-logo.svg            rounded tile (the master)
  brand/ibunga-logo-square.svg     full square, for places that round or crop it themselves
  brand/ibunga-logo-1080.png       rounded tile, see-through corners
  brand/ibunga-profile-1080.png    full square for TikTok / Instagram / Facebook profile photos (they crop to a circle)
  brand/ibunga-lockup-light.png    logo + "ibunga" word, light background (banners, documents)
  brand/ibunga-lockup-dark.png     the same on dark
  brand/ibunga-share-1200x630.png  the picture shown when a page is shared on WhatsApp / Facebook (copied to static/)
  static/logo.svg                  header logo and browser-tab icon
  static/favicon-48.png            browser-tab icon as a picture (Google search shows a 48 px multiple)
  static/icon-192.png, icon-512.png, icon-maskable-512.png, apple-touch-icon.png   phone home-screen icons
  static/share.png                 = ibunga-share-1200x630.png
  root-files/favicon.ico           16/32/48 px, for browsers and crawlers that ask for /favicon.ico
"""
import os, pathlib, shutil
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
BRAND, STATIC, RF = ROOT / "brand", ROOT / "static", ROOT / "root-files"

PINK_TOP, PINK_BOTTOM, YELLOW, PLUM = "#e2618d", "#b8325e", "#f7c948", "#3a1a26"
PETALS = ('<circle cx="256" cy="150" r="96"/><circle cx="357" cy="223" r="96"/><circle cx="318" cy="342" r="96"/>'
          '<circle cx="194" cy="342" r="96"/><circle cx="155" cy="223" r="96"/><circle cx="256" cy="256" r="40"/>')
FIGURE = ('<circle cx="226" cy="176" r="50" fill="#fff"/>'
          '<path d="M170 262 C 150 320, 176 392, 248 404 C 318 414, 366 366, 360 300" fill="none" stroke="#fff" '
          'stroke-width="44" stroke-linecap="round"/>'
          f'<circle cx="300" cy="296" r="40" fill="{YELLOW}"/>')


def logo_svg(rx=112, scale=1.0, gid="ibg"):
    """The logo as SVG text. rx = corner rounding of the tile (0 = full square); scale shrinks the drawing inside."""
    inner = f'<g fill="#fff" opacity=".22">{PETALS}</g>{FIGURE}'
    if scale != 1:
        inner = f'<g transform="translate(256 256) scale({scale}) translate(-256 -256)">{inner}</g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">'
            f'<defs><linearGradient id="{gid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{PINK_TOP}"/>'
            f'<stop offset="1" stop-color="{PINK_BOTTOM}"/></linearGradient></defs>'
            f'<rect width="512" height="512" rx="{rx}" fill="url(#{gid})"/>{inner}</svg>')


FONT = '<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;800&display=swap" rel="stylesheet">'


def lockup_html(dark):
    bg, word, accent, sub = ("#1f1418", "#fff", "#f07da1", "#d9b8c4") if dark else ("#ffffff", PLUM, PINK_BOTTOM, "#7a5a66")
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONT}<style>
html,body{{margin:0;background:{bg}}}
.w{{display:inline-flex;align-items:center;gap:36px;padding:60px 80px;font-family:'Plus Jakarta Sans',sans-serif}}
.w svg{{width:240px;height:240px;display:block}}
b{{display:block;font-size:150px;font-weight:800;letter-spacing:-3px;line-height:1;color:{word}}} b i{{font-style:normal;color:{accent}}}
small{{display:block;font-size:40px;font-weight:600;color:{sub};margin-top:10px}}
</style></head><body><div class="w" id="cap">{logo_svg()}<div><b>i<i>bunga</i></b><small>ibunga.my</small></div></div></body></html>"""


def share_html():
    return f"""<!doctype html><html><head><meta charset="utf-8">{FONT}<style>
html,body{{margin:0}}
.c{{width:1200px;height:630px;box-sizing:border-box;padding:0 90px;display:flex;align-items:center;gap:60px;
   background:linear-gradient(135deg,#fff5f8 0%,#fde3ec 100%);font-family:'Plus Jakarta Sans',sans-serif}}
.c svg{{width:330px;height:330px;flex:none;filter:drop-shadow(0 18px 30px rgba(184,50,94,.25))}}
b{{display:block;font-size:130px;font-weight:800;letter-spacing:-3px;line-height:1;color:{PLUM}}} b i{{font-style:normal;color:{PINK_BOTTOM}}}
p{{margin:22px 0 0;font-size:35px;line-height:1.3;font-weight:600;color:#5c3a47}}
small{{display:block;margin-top:22px;font-size:32px;font-weight:800;color:{PINK_BOTTOM}}}
</style></head><body><div class="c" id="cap">{logo_svg()}<div><b>i<i>bunga</i></b>
<p>Teman hamil &amp; berpantang<br>Pregnancy &amp; pantang companion</p><small>ibunga.my</small></div></div></body></html>"""


def main():
    BRAND.mkdir(exist_ok=True)
    tile, square = logo_svg(), logo_svg(rx=0)
    (BRAND / "ibunga-logo.svg").write_text(tile, encoding="utf-8")
    (BRAND / "ibunga-logo-square.svg").write_text(square, encoding="utf-8")
    (STATIC / "logo.svg").write_text(tile, encoding="utf-8")

    pngs = [  # (svg, size, path)
        (tile, 1080, BRAND / "ibunga-logo-1080.png"),
        (logo_svg(rx=0, scale=0.94), 1080, BRAND / "ibunga-profile-1080.png"),
        (tile, 512, STATIC / "icon-512.png"),
        (tile, 192, STATIC / "icon-192.png"),
        (tile, 48, STATIC / "favicon-48.png"),
        (logo_svg(rx=0, scale=0.80), 512, STATIC / "icon-maskable-512.png"),  # Android masks to a circle/shape: keep inside the safe zone
        (logo_svg(rx=0, scale=0.94), 180, STATIC / "apple-touch-icon.png"),    # iPhone rounds the corners itself; no see-through parts
    ]
    with sync_playwright() as p:
        b = p.chromium.launch()
        for svg, size, out in pngs:
            pg = b.new_page(viewport={"width": size, "height": size})
            pg.set_content(f'<html><body style="margin:0;background:transparent">'
                           f'<div style="width:{size}px;height:{size}px">{svg.replace("<svg ", f"<svg width=\"{size}\" height=\"{size}\" ", 1)}</div></body></html>')
            pg.screenshot(path=str(out), omit_background=True, clip={"x": 0, "y": 0, "width": size, "height": size})
            pg.close()
        for html, out in [(lockup_html(False), BRAND / "ibunga-lockup-light.png"), (lockup_html(True), BRAND / "ibunga-lockup-dark.png"),
                          (share_html(), BRAND / "ibunga-share-1200x630.png")]:
            pg = b.new_page(viewport={"width": 1400, "height": 700})
            pg.set_content(html)
            pg.wait_for_timeout(1200)  # web font
            pg.locator("#cap").screenshot(path=str(out))
            pg.close()
        b.close()
    # the apple icon must have no see-through pixels
    Image.open(STATIC / "apple-touch-icon.png").convert("RGB").save(STATIC / "apple-touch-icon.png")
    Image.open(STATIC / "icon-maskable-512.png").convert("RGB").save(STATIC / "icon-maskable-512.png")
    shutil.copyfile(BRAND / "ibunga-share-1200x630.png", STATIC / "share.png")
    Image.open(STATIC / "icon-512.png").save(RF / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("done")


if __name__ == "__main__":
    main()
