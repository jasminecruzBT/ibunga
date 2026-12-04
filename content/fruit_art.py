"""Small drawn fruit pictures (inline SVG) for the week-by-week baby sizes, for fruits that have no emoji or whose
nearest emoji is a different fruit (owner, 4 Dec: "this is not papaya" - 🍈 is a melon).

Each picture is 64x64, sized 1em so it sits exactly where an emoji would (week strip, Today card, week page...).
Fixed colours on purpose: they are fruit colours, shown on a light tile in both light and dark mode.
Drawn for this site - no third-party images."""
import math


def _svg(body):
    return ('<svg class="fruit-svg" viewBox="0 0 64 64" width="1em" height="1em" aria-hidden="true">'
            + body + "</svg>")


def _f(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _pt(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def _shine(cx, cy, rx, ry, rot=-30, op=.35):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff" opacity="{op}" transform="rotate({rot} {cx} {cy})"/>'


# --- papaya (weeks 22, 32): cut in half - green skin, orange flesh, black seeds
_PP = 'translate(32 33) scale({s}) translate(-32 -33)'
_PPATH = 'M32 5C40 5 46 16 48 30C50 46 44 59 32 59C20 59 14 46 16 30C18 16 24 5 32 5Z'
PAPAYA = _svg('<g transform="rotate(-30 32 32)">'
              '<rect x="30.4" y="1" width="3.2" height="6" rx="1.4" fill="#6d4c41"/>'
              f'<path d="{_PPATH}" fill="#689f38"/>'
              f'<path d="{_PPATH}" fill="#fbc02d" transform="{_PP.format(s=.9)}"/>'
              f'<path d="{_PPATH}" fill="#ff7a3d" transform="{_PP.format(s=.84)}"/>'
              '<ellipse cx="32" cy="37" rx="7.5" ry="14" fill="#e8562a"/>'
              + "".join(f'<circle cx="{x}" cy="{y}" r="2.1" fill="#2b2118"/>' for x, y in
                        ((32, 26), (29, 30), (35, 30), (28.5, 35), (32, 34), (35.5, 35), (28.5, 40), (32, 39), (35.5, 40),
                         (29.5, 45), (34.5, 45), (32, 48.5)))
              + '</g>')

# --- longan (week 8): a small bunch on a twig, the front one cut open - white flesh, dark seed ("dragon eye")
LONGAN = _svg(
    '<path d="M20 3C25 8 29 12 31 19M30 15 20 24M31 17 44 24M31 19 32 32" stroke="#7a5230" stroke-width="2.6" fill="none" stroke-linecap="round"/>'
    '<circle cx="19" cy="32" r="12" fill="#c9a266" stroke="#9d7943" stroke-width="1.6"/>'
    '<circle cx="45" cy="31" r="12" fill="#c9a266" stroke="#9d7943" stroke-width="1.6"/>'
    + "".join(f'<circle cx="{x}" cy="{y}" r="1" fill="#9d7943" opacity=".7"/>' for x, y in
              ((14, 28), (21, 26), (16, 36), (24, 34), (41, 26), (49, 29), (44, 37), (51, 35)))
    + _shine(15, 27, 4, 2.5) + _shine(41, 26, 4, 2.5)
    + '<circle cx="32" cy="47" r="14" fill="#c9a266" stroke="#9d7943" stroke-width="1.6"/>'
    '<circle cx="32" cy="47" r="11" fill="#f4efe1"/>'
    '<circle cx="32" cy="47" r="5.2" fill="#2d1d12"/><circle cx="30.4" cy="45.4" r="1.5" fill="#fff" opacity=".8"/>'
    + _shine(27, 42, 3, 1.6, op=.6))

# --- date / kurma (week 11): three wrinkled dark-brown dates
def _date(cx, cy, rot):
    return (f'<g transform="rotate({rot} {cx} {cy})">'
            f'<ellipse cx="{cx}" cy="{cy}" rx="9.5" ry="17" fill="#6e3419" stroke="#4b210d" stroke-width="1.4"/>'
            f'<path d="M{cx - 4} {cy - 9}C{cx - 1} {cy - 4} {cx - 5} {cy + 2} {cx - 2} {cy + 8}M{cx + 3} {cy - 11}C{cx + 5} {cy - 4} {cx + 2} {cy + 3} {cx + 4} {cy + 10}" '
            f'stroke="#4b210d" stroke-width="1.2" fill="none" stroke-linecap="round" opacity=".8"/>'
            f'<ellipse cx="{cx}" cy="{cy - 16}" rx="3.2" ry="1.8" fill="#d6a54b"/>'
            + _shine(cx - 4, cy - 6, 2, 5.5, rot=8, op=.28) + '</g>')


DATE = _svg(_date(20, 28, -28) + _date(44, 27, 26) + _date(32, 44, 80))

# --- chiku / sapodilla (week 13): one whole, one cut - brown skin, soft brown flesh, shiny black seeds
CHIKU = _svg(
    '<rect x="40" y="4" width="3" height="7" rx="1.3" fill="#5d4027" transform="rotate(20 41 8)"/>'
    '<ellipse cx="40" cy="25" rx="17" ry="16" fill="#8a6141" stroke="#6b4a30" stroke-width="1.4"/>'
    + "".join(f'<circle cx="{x}" cy="{y}" r=".9" fill="#6b4a30" opacity=".6"/>' for x, y in
              ((33, 18), (43, 15), (50, 22), (38, 30), (47, 32), (31, 26), (53, 28)))
    + _shine(34, 17, 5, 2.6, op=.25)
    + '<g transform="rotate(-18 25 42)">'
    '<ellipse cx="25" cy="42" rx="17" ry="18" fill="#7a5236"/>'
    '<ellipse cx="25" cy="42" rx="15" ry="16" fill="#c98b52"/>'
    '<ellipse cx="25" cy="42" rx="5" ry="6" fill="#e5b77f"/>'
    + "".join(f'<ellipse cx="{_f(_pt(25, 42, 8.6, a)[0])}" cy="{_f(_pt(25, 42, 8.6, a)[1])}" rx="2.1" ry="4.4" fill="#1d1410" '
              f'transform="rotate({a + 90} {_f(_pt(25, 42, 8.6, a)[0])} {_f(_pt(25, 42, 8.6, a)[1])})"/>' for a in (-90, -18, 54, 126, 198))
    + '</g>')

# --- pomegranate (week 17): round red fruit with its crown
POMEGRANATE = _svg(
    '<circle cx="32" cy="37" r="23" fill="#c8282b" stroke="#981c1f" stroke-width="1.6"/>'
    '<path d="M44 20C52 26 56 36 52 47C50 52 46 56 41 58C49 50 51 38 44 20Z" fill="#9e1d20" opacity=".55"/>'
    '<path d="M23 18 20 6 26 11 28 3 32 10 36 3 38 11 44 6 41 18C36 16 28 16 23 18Z" fill="#a82225" stroke="#7d1719" stroke-width="1.4" stroke-linejoin="round"/>'
    '<path d="M27 15 32 9 37 15" stroke="#7d1719" stroke-width="1.2" fill="none"/>'
    + _shine(22, 30, 7, 4, op=.4) + _shine(18, 38, 1.8, 1.2, op=.5))

# --- cauliflower (week 25): white curds wrapped in green leaves
_CF = ((22, 31, 9), (42, 31, 9), (32, 23, 10), (26, 26, 8), (38, 26, 8), (27, 36, 9), (37, 36, 9), (32, 31, 9))
CAULIFLOWER = _svg(
    '<path d="M32 60C14 58 4 44 8 27C15 36 23 42 32 45Z" fill="#4f9a45"/>'
    '<path d="M32 60C50 58 60 44 56 27C49 36 41 42 32 45Z" fill="#4f9a45"/>'
    + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#f6f1e2" stroke="#d8cdae" stroke-width="1.3"/>' for x, y, r in _CF)
    + "".join(f'<circle cx="{x}" cy="{y}" r="1.4" fill="#e3d9bd"/>' for x, y in ((24, 30), (31, 21), (40, 30), (29, 37), (35, 35), (33, 28)))
    + '<path d="M32 62C18 56 12 46 14 38C21 44 27 46 32 46C37 46 43 44 50 38C52 46 46 56 32 62Z" fill="#62b055"/>'
    '<path d="M32 61V48M22 52 30 47M42 52 34 47" stroke="#a5d68f" stroke-width="1.6" fill="none" stroke-linecap="round"/>')

# --- pomelo / limau bali (week 28): one whole, one cut - thick white pith, pink segments
def _pomelo_segments(cx, cy):
    out = []
    for i in range(10):
        a0, a1 = i * 36 + 4, (i + 1) * 36 - 4
        p0, p1, q0, q1 = _pt(cx, cy, 13.2, a0), _pt(cx, cy, 13.2, a1), _pt(cx, cy, 2.4, a0), _pt(cx, cy, 2.4, a1)
        out.append(f'<path d="M{_f(q0[0])} {_f(q0[1])}L{_f(p0[0])} {_f(p0[1])}A13.2 13.2 0 0 1 {_f(p1[0])} {_f(p1[1])}'
                   f'L{_f(q1[0])} {_f(q1[1])}Z" fill="#f28c9c"/>')
    return "".join(out)


POMELO = _svg(
    '<path d="M44 4C42 2 37 3 36 7" stroke="#5d4027" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    '<path d="M44 5C50 0 58 2 60 8C53 11 47 10 44 5Z" fill="#4e8f3a"/>'
    '<circle cx="41" cy="25" r="19" fill="#bcd259" stroke="#98ad3d" stroke-width="1.4"/>' + _shine(33, 16, 6, 3, op=.35)
    + '<circle cx="24" cy="41" r="20" fill="#a3bb3f"/><circle cx="24" cy="41" r="18.2" fill="#f8f2df"/>'
    + _pomelo_segments(24, 41) + '<circle cx="24" cy="41" r="1.8" fill="#f8f2df"/>')

# --- butternut squash (week 29): pale tan, long neck and round bottom
BUTTERNUT = _svg(
    '<g transform="rotate(22 32 32)">'
    '<rect x="29.6" y="2" width="4.8" height="8" rx="1.6" fill="#7a5a2e"/>'
    '<path d="M26.5 10C26 7 38 7 37.5 10C38.5 20 38.5 27 42.5 33C51 42 49 59 32 59C15 59 13 42 21.5 33C25.5 27 25.5 20 26.5 10Z" '
    'fill="#ecb874" stroke="#c78f4b" stroke-width="1.6"/>'
    '<path d="M32 12V30M27.5 40C27 47 28 53 30 57M36.5 40C37 47 36 53 34 57" stroke="#d29c58" stroke-width="1.2" fill="none" opacity=".7"/>'
    + _shine(29, 20, 1.8, 6, rot=0, op=.4) + _shine(23, 43, 2.5, 5, rot=10, op=.3) + '</g>')

# --- kundur / winter melon (week 34): long dark-green melon with a white waxy bloom, and a slice - white flesh
WINTER_MELON = _svg(
    '<g transform="rotate(-24 40 25)">'
    '<rect x="15.5" y="22" width="4" height="6" rx="1.3" fill="#6b4a2b"/>'
    '<ellipse cx="40" cy="25" rx="22" ry="17" fill="#4a7537" stroke="#3a612c" stroke-width="1.4"/>'
    '<ellipse cx="40" cy="25" rx="21" ry="16" fill="#dfe9d2" opacity=".28"/>'
    + "".join(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="#eef3e6" opacity=".38"/>' for x, y, rx, ry in
              ((32, 16, 6, 3.2), (47, 15, 5, 2.6), (54, 26, 3.5, 4), (40, 34, 7, 3), (28, 28, 3.5, 3)))
    + "".join(f'<circle cx="{x}" cy="{y}" r="1" fill="#f4f7ee" opacity=".85"/>' for x, y in
              ((26, 20), (36, 12), (42, 22), (50, 20), (57, 30), (33, 34), (47, 33), (38, 28)))
    + '</g>'
    '<circle cx="21" cy="45" r="16" fill="#3f6c30"/><circle cx="21" cy="45" r="14.4" fill="#f5f7ef"/>'
    '<circle cx="21" cy="45" r="7" fill="#e9e6cf"/>'
    + "".join(f'<ellipse cx="{_f(_pt(21, 45, 4.3, a)[0])}" cy="{_f(_pt(21, 45, 4.3, a)[1])}" rx="1.2" ry="2.5" fill="#d3bf7f" '
              f'transform="rotate({a + 90} {_f(_pt(21, 45, 4.3, a)[0])} {_f(_pt(21, 45, 4.3, a)[1])})"/>' for a in range(0, 360, 45)))

# --- cempedak (week 38): long bumpy yellow-brown fruit, and one orange flesh pod
def _cempedak_bumps():
    out = []
    for row in range(-6, 7):
        for col in range(-3, 4):
            x, y = 32 + col * 4.4 + (2.2 if row % 2 else 0), 32 + row * 4
            if ((x - 32) / 12.5) ** 2 + ((y - 32) / 24) ** 2 < 1:
                out.append(f'<circle cx="{_f(x)}" cy="{_f(y)}" r="1.25" fill="#8a7527"/>')
    return "".join(out)


CEMPEDAK = _svg(
    '<g transform="rotate(-32 32 32)">'
    '<path d="M32 7V2" stroke="#6b4a2b" stroke-width="3.2" stroke-linecap="round"/>'
    '<ellipse cx="32" cy="32" rx="15" ry="27" fill="#bea03f" stroke="#927a2c" stroke-width="1.6"/>'
    + _cempedak_bumps() + _shine(26, 20, 2.5, 8, rot=0, op=.3) + '</g>'
    '<g transform="rotate(25 48 50)"><ellipse cx="48" cy="50" rx="7" ry="10.5" fill="#f5a531" stroke="#d9861b" stroke-width="1.3"/>'
    + _shine(45.5, 46, 1.8, 3.5, rot=0, op=.5) + '</g>')

# --- durian (week 40): spiky green-brown king of fruits, split open to show the yellow flesh
def _durian():
    cx, cy, rx, ry = 32, 37, 21, 22
    spikes = []
    for i in range(22):
        a = i * 360 / 22
        t = math.radians(a)
        bx, by = cx + rx * math.cos(t), cy + ry * math.sin(t)
        nx, ny = math.cos(t), math.sin(t)
        tx, ty = bx + 5.5 * nx, by + 5.5 * ny
        l = (bx - 3 * ny, by + 3 * nx)
        r = (bx + 3 * ny, by - 3 * nx)
        spikes.append(f'<path d="M{_f(l[0])} {_f(l[1])}L{_f(tx)} {_f(ty)}L{_f(r[0])} {_f(r[1])}Z" fill="#7d8b2f" stroke="#5f6b22" stroke-width="1" stroke-linejoin="round"/>')
    inner = []
    for row in range(-4, 5):
        for col in range(-4, 5):
            x, y = cx + col * 5 + (2.5 if row % 2 else 0), cy + row * 4.6
            if ((x - cx) / (rx - 3)) ** 2 + ((y - cy) / (ry - 3)) ** 2 < 1:
                inner.append(f'<path d="M{_f(x - 2)} {_f(y + 1.4)}L{_f(x)} {_f(y - 2)}L{_f(x + 2)} {_f(y + 1.4)}Z" fill="#6e7b28"/>')
    return ("".join(spikes)
            + f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#93a23e" stroke="#5f6b22" stroke-width="1.4"/>'
            + "".join(inner)
            + '<path d="M28 8C28 5 36 5 36 8V16H28Z" fill="#6b4a2b"/>'
            + '<path d="M22 46C28 35 38 30 46 30C42 41 33 48 22 46Z" fill="#fbf1c7" stroke="#5f6b22" stroke-width="1.3"/>'
            + '<ellipse cx="30" cy="42" rx="5.5" ry="3.8" fill="#f6cf3f" transform="rotate(-30 30 42)"/>'
            + '<ellipse cx="39" cy="36" rx="5" ry="3.5" fill="#f6cf3f" transform="rotate(-30 39 36)"/>')


DURIAN = _svg(_durian())

# --- shared: the segments of a cut citrus fruit (lime, calamansi)
def _segments(cx, cy, ro, ri, n, fill, gap=4):
    out = []
    for i in range(n):
        a0, a1 = i * 360 / n + gap, (i + 1) * 360 / n - gap
        p0, p1, q0, q1 = _pt(cx, cy, ro, a0), _pt(cx, cy, ro, a1), _pt(cx, cy, ri, a0), _pt(cx, cy, ri, a1)
        out.append(f'<path d="M{_f(q0[0])} {_f(q0[1])}L{_f(p0[0])} {_f(p0[1])}A{ro} {ro} 0 0 1 {_f(p1[0])} {_f(p1[1])}'
                   f'L{_f(q1[0])} {_f(q1[1])}Z" fill="{fill}"/>')
    return "".join(out)


# --- poppy seed (week 4): a little heap of tiny slate-grey seeds
def _poppy():
    seeds = []
    for i, n in enumerate((9, 8, 7, 6, 4, 3)):
        for k in range(n):
            x = 32 + (k - (n - 1) / 2) * 5.6 + (1.2 if (i + k) % 3 == 0 else -0.6)
            y = 55 - i * 4.6 + (0.8 if k % 2 else -0.4)
            seeds.append((x, y, (i * 37 + k * 53) % 180))
    seeds += [(9, 58, 30), (56, 57, 120), (14, 50, 75), (51, 48, 10), (44, 22, 60), (22, 28, 140)]
    return "".join(f'<ellipse cx="{_f(x)}" cy="{_f(y)}" rx="3.1" ry="2.4" fill="#56617a" stroke="#3b4457" stroke-width=".9" '
                   f'transform="rotate({r} {_f(x)} {_f(y)})"/>' for x, y, r in seeds)


POPPY_SEED = _svg(_poppy())

# --- sesame seed (week 5): flat cream teardrop seeds
_SES = 'M0 -15C6 -9 9 4 4.5 12C2 15 -2 15 -4.5 12C-9 4 -6 -9 0 -15Z'
SESAME_SEED = _svg("".join(
    f'<g transform="translate({x} {y}) rotate({r}) scale({s})"><path d="{_SES}" fill="#f2e0b5" stroke="#c9ad72" stroke-width="1.5"/>'
    f'<path d="M0 -10V9" stroke="#e0c78f" stroke-width="1.2"/><ellipse cx="-2.5" cy="-2" rx="1.6" ry="5" fill="#fff" opacity=".55"/></g>'
    for x, y, r, s in ((19, 26, -35, .95), (46, 28, 30, .95), (33, 40, 8, 1.35))))

# --- calamansi / limau kasturi (week 10): small round green fruits, one cut - orange flesh
CALAMANSI = _svg(
    '<path d="M38 12C44 3 56 3 60 8C54 15 44 16 38 12Z" fill="#3f8a35"/><path d="M39 12 57 7" stroke="#7cc06a" stroke-width="1.2"/>'
    + "".join(f'<circle cx="{x}" cy="{y}" r="12" fill="#4f9a2f" stroke="#3b7a22" stroke-width="1.4"/>'
              f'<ellipse cx="{x + 4}" cy="{y + 4}" rx="6.5" ry="5.5" fill="#f2a33a" opacity=".55"/>'
              f'<circle cx="{x}" cy="{y - 11}" r="1.6" fill="#3b7a22"/>' + _shine(x - 4, y - 4, 3.5, 2) for x, y in ((19, 24), (44, 26)))
    + '<circle cx="31" cy="45" r="15" fill="#4f9a2f"/><circle cx="31" cy="45" r="13.4" fill="#f8ecc0"/>'
    + _segments(31, 45, 11.6, 1.8, 8, "#f6a02e") + '<circle cx="31" cy="45" r="1.5" fill="#f8ecc0"/>')

# --- lime / limau nipis (week 12): bright green, one whole and one cut - pale green flesh
LIME = _svg(
    '<g transform="rotate(-20 41 24)"><ellipse cx="41" cy="24" rx="19" ry="15.5" fill="#6db540" stroke="#4f9330" stroke-width="1.4"/>'
    '<ellipse cx="60.5" cy="24" rx="2.2" ry="2.6" fill="#4f9330"/><ellipse cx="21.5" cy="24" rx="1.6" ry="2" fill="#4f9330"/>'
    + "".join(f'<circle cx="{x}" cy="{y}" r=".8" fill="#4f9330" opacity=".6"/>' for x, y in ((34, 18), (46, 15), (52, 25), (40, 30), (30, 27)))
    + _shine(34, 16, 6, 2.6, rot=0) + '</g>'
    '<circle cx="24" cy="42" r="19" fill="#5aa333"/><circle cx="24" cy="42" r="17" fill="#eef5cd"/>'
    + _segments(24, 42, 14.8, 2.2, 10, "#c5e06a", gap=3.5) + '<circle cx="24" cy="42" r="2" fill="#eef5cd"/>'
    + _shine(18, 36, 3, 1.6, op=.6))

# --- pumpkin / labu (week 35): plain ribbed orange pumpkin (the 🎃 emoji has a carved Halloween face)
PUMPKIN = _svg(
    '<path d="M32 18C31 12 33 7 38 4" stroke="#5b7a2e" stroke-width="4.5" fill="none" stroke-linecap="round"/>'
    '<path d="M36 14C42 11 47 13 48 17C44 19 39 18 36 14Z" fill="#6a9a3a"/>'
    + "".join(f'<ellipse cx="{x}" cy="38" rx="{rx}" ry="{ry}" fill="{f}" stroke="#c4650f" stroke-width="1.4"/>' for x, rx, ry, f in
              ((14, 11, 17, "#e8801f"), (50, 11, 17, "#e8801f"), (22, 12, 20, "#f08a24"), (42, 12, 20, "#f08a24"), (32, 11, 21.5, "#f59a33")))
    + _shine(29, 28, 2, 7, rot=0, op=.35) + _shine(19, 32, 1.6, 5, rot=0, op=.25))

FRUIT = {"papaya": PAPAYA, "longan": LONGAN, "date": DATE, "chiku": CHIKU, "pomegranate": POMEGRANATE,
         "cauliflower": CAULIFLOWER, "pomelo": POMELO, "butternut": BUTTERNUT, "winter_melon": WINTER_MELON,
         "cempedak": CEMPEDAK, "durian": DURIAN,
         "poppy_seed": POPPY_SEED, "sesame_seed": SESAME_SEED, "calamansi": CALAMANSI, "lime": LIME, "pumpkin": PUMPKIN}
