"""Simple drawn illustrations (inline SVG) for the newborn pages - drawn for this site, no third-party images.
Colours come from CSS classes in style.css (.ill ...), so they follow light / dark mode.
Each function takes x (the EN/MS chooser) for the short labels and the screen-reader description."""


def _svg(x, w, h, desc_en, desc_ms, inner):
    d = x(desc_en, desc_ms)
    return (f'<svg class="ill" viewBox="0 0 {w} {h}" role="img" aria-label="{d}" xmlns="http://www.w3.org/2000/svg">'
            f'<title>{d}</title>{inner}</svg>')


def eye_wipe(x):
    """Sticky eye: wipe from the corner by the nose outwards."""
    return _svg(x, 300, 140, "Drawing: wipe the eye from the corner by the nose outwards", "Lukisan: lap mata dari sudut dekat hidung ke arah luar", f"""
<defs><marker id="ah-eye" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="rosef" d="M0 0 L10 5 L0 10 z"/></marker></defs>
<path class="skin" d="M20 20 H280 V125 H20 Z" opacity=".35"/>
<path class="ln" d="M44 18 Q60 62 46 118"/>
<path class="white ln" d="M78 62 Q150 14 226 62 Q150 104 78 62 Z"/>
<circle cx="152" cy="61" r="21" class="iris"/><circle cx="152" cy="61" r="9" class="pupil"/><circle cx="158" cy="55" r="4" fill="#fff"/>
<circle cx="86" cy="66" r="5" class="goo"/><circle cx="94" cy="72" r="3.5" class="goo"/>
<path class="rose" d="M84 92 Q152 128 222 92" marker-end="url(#ah-eye)"/>
<circle cx="84" cy="92" r="9" class="white ln"/>
<text x="54" y="135">{x("nose", "hidung")}</text><text x="226" y="135">{x("outwards", "ke luar")}</text>""")


def tongue_tie(x):
    """Tongue-tie: short band under the tongue, heart-shaped tip."""
    return _svg(x, 300, 152, "Drawing: a short band of skin under the lifted tongue, and a heart-shaped tongue tip", "Lukisan: tali lidah yang pendek di bawah lidah yang diangkat, dan hujung lidah berbentuk hati", f"""
<ellipse cx="140" cy="78" rx="92" ry="58" class="lips ln"/>
<ellipse cx="140" cy="80" rx="72" ry="42" class="mouth"/>
<path class="tongue ln" d="M88 98 Q90 44 128 46 Q134 47 140 56 Q146 47 152 46 Q190 44 192 98 Z"/>
<path class="ln" d="M78 104 Q140 124 202 104"/>
<path class="rose" style="stroke-width:5" d="M140 96 L140 112"/>
<path class="lead" d="M137 108 L96 140"/><text x="6" y="146">{x("short band", "tali lidah pendek")}</text>
<path class="lead" d="M137 54 L92 16"/><text x="6" y="16">{x("heart shape", "bentuk hati")}</text>""")


def blue_spots(x):
    """Blue-grey birthmarks on the lower back and bottom."""
    return _svg(x, 300, 150, "Drawing: blue-grey patches on a baby's lower back and bottom", "Lukisan: tompok biru-kelabu di belakang bawah dan punggung bayi", f"""
<path class="skin ln" d="M92 14 Q150 4 208 14 L214 82 Q216 104 200 116 Q176 136 150 122 Q124 136 100 116 Q84 104 86 82 Z"/>
<path class="ln faint" d="M150 20 L150 92 M150 104 L150 124"/>
<ellipse cx="134" cy="90" rx="23" ry="14" class="spot"/><ellipse cx="170" cy="100" rx="16" ry="11" class="spot"/><ellipse cx="152" cy="70" rx="12" ry="8" class="spot"/>
<path class="lead" d="M118 96 L70 134"/><text x="6" y="146">{x("blue-grey spots", "tompok biru-kelabu")}</text>""")


def belly_bulge(x):
    """Umbilical hernia: a soft, raised belly button (front view of the tummy)."""
    return _svg(x, 300, 150, "Drawing: a baby's tummy from the front with a soft, raised bulge at the belly button", "Lukisan: perut bayi dari depan dengan bonjolan lembut yang menonjol di pusat", f"""
<path class="skin ln" d="M92 8 Q150 -2 208 8 Q238 70 222 132 Q150 150 78 132 Q62 70 92 8 Z"/>
<path class="ln faint" d="M110 132 Q150 120 190 132"/>
<circle cx="150" cy="80" r="15" class="bump ln"/>
<ellipse cx="145" cy="74" rx="5" ry="3.5" fill="#fff" opacity=".7"/>
<path class="ln faint" d="M137 97 Q150 103 163 97"/>
<path class="lead" d="M166 76 L230 40"/><text x="294" y="34" text-anchor="end">{x("soft bulge", "bonjolan lembut")}</text>""")


def nappies(x):
    """From day 5: at least 6 heavy wet nappies and 2 yellow poos a day."""
    drop = "M0 -9 Q7 0 0 6 Q-7 0 0 -9 Z"
    items = "".join(
        f'<g transform="translate({22 + i * 46} 26)"><path class="white ln" d="M0 0 L36 0 L36 12 Q30 34 18 38 Q6 34 0 12 Z"/>'
        f'<path class="drop" transform="translate(18 18)" d="{drop}"/></g>' for i in range(6))
    poos = "".join(f'<circle cx="{110 + i * 40}" cy="96" r="11" class="goo ln"/>' for i in range(2))
    return _svg(x, 300, 125, "Drawing: six wet nappies and two yellow poos - what to expect each day from day 5", "Lukisan: enam lampin basah dan dua najis kuning - jangkaan setiap hari mulai hari ke-5", f"""
{items}<text x="22" y="82">{x("6+ heavy, wet", "6+ basah, berat")}</text>{poos}<text x="166" y="100">{x("2+ yellow poos", "2+ najis kuning")}</text>""")


def safe_cot(x):
    """Safe sleep: own cot next to the parents' bed, baby on the back, feet at the foot of the cot, nothing else in the cot."""
    return _svg(x, 320, 180, "Drawing: baby asleep on their back in their own empty cot next to the parents' bed, feet touching the bottom of the cot", "Lukisan: bayi tidur telentang di dalam katil sendiri yang kosong di sebelah katil ibu bapa, kaki menyentuh hujung bawah katil", f"""
<rect x="16" y="18" width="160" height="148" rx="10" class="soft ln"/>
<rect x="30" y="28" width="58" height="26" rx="8" class="white ln"/><rect x="104" y="28" width="58" height="26" rx="8" class="white ln"/>
<text x="44" y="120">{x("your bed", "katil ibu bapa")}</text>
<rect x="190" y="18" width="114" height="148" rx="6" class="white ln"/>
<path class="ln faint" d="M190 30 H304 M190 154 H304"/>
<circle cx="247" cy="96" r="14" class="skin ln"/>
<path class="ln" d="M240 95 q3 3 6 0 M249 95 q3 3 6 0"/>
<rect x="229" y="110" width="36" height="52" rx="12" class="bag ln"/>
<text x="247" y="178" text-anchor="middle" style="font-size:11px">{x("feet at the foot end", "kaki di hujung katil")}</text>
<text x="247" y="46" text-anchor="middle" style="font-size:11px">{x("no pillow", "tiada bantal")}</text>
<text x="247" y="60" text-anchor="middle" style="font-size:11px">{x("no toys", "tiada patung")}</text>""")
