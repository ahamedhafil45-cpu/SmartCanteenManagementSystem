"""
tools/food_art.py
Draws the flat-style SVG food illustrations used on the menu cards.
Every illustration is 400x300 and fully self-contained (no external files),
so the site looks right even without an internet connection.
"""

W, H = 400, 300


def _wrap(bg1, bg2, body, uid):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
        f'<defs>'
        f'<linearGradient id="bg{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg1}"/><stop offset="1" stop-color="{bg2}"/></linearGradient>'
        f'<linearGradient id="steel{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#f4f7f8"/><stop offset="0.55" stop-color="#cfd8dc"/><stop offset="1" stop-color="#eceff1"/></linearGradient>'
        f'</defs>'
        f'<rect width="{W}" height="{H}" fill="url(#bg{uid})"/>'
        f'<circle cx="352" cy="38" r="70" fill="#fff" opacity=".16"/>'
        f'<circle cx="30" cy="285" r="90" fill="#fff" opacity=".12"/>'
        f'{body}</svg>'
    )


def shadow(cx, cy, rx, ry):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#000" opacity=".14"/>'


def plate(cx, cy, rx, ry, uid, inner="#f9fbfb"):
    return (
        shadow(cx + 6, cy + 14, rx, ry)
        + f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#steel{uid})"/>'
        + f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 14}" ry="{ry - 8}" fill="{inner}"/>'
        + f'<ellipse cx="{cx}" cy="{cy}" rx="{rx - 14}" ry="{ry - 8}" fill="none" stroke="#b0bec5" stroke-width="1.5" opacity=".6"/>'
    )


def katori(cx, cy, color, uid, rx=34, ry=21, extra=""):
    return (
        shadow(cx + 3, cy + 7, rx, ry)
        + f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="url(#steel{uid})"/>'
        + f'<ellipse cx="{cx}" cy="{cy + 1}" rx="{rx - 7}" ry="{ry - 6}" fill="{color}"/>'
        + f'<ellipse cx="{cx - rx * 0.28}" cy="{cy - ry * 0.18}" rx="{rx * 0.3}" ry="{ry * 0.2}" fill="#fff" opacity=".28"/>'
        + extra
    )


def bowl(cx, cy, rx, depth, shell, inner, uid, rim="#ffffff"):
    """Side-view bowl with a visible top opening."""
    return (
        shadow(cx + 5, cy + depth + 10, rx, 14)
        + f'<path d="M{cx - rx} {cy} Q{cx - rx + 8} {cy + depth + 6} {cx} {cy + depth + 8} Q{cx + rx - 8} {cy + depth + 6} {cx + rx} {cy}Z" fill="{shell}"/>'
        + f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{rx * 0.28}" fill="{rim}"/>'
        + f'<ellipse cx="{cx}" cy="{cy + 2}" rx="{rx - 10}" ry="{rx * 0.28 - 5}" fill="{inner}"/>'
    )


def dots(points, color, r=3, opacity=1):
    return "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{color}" opacity="{opacity}"/>' for x, y in points)


# ---------------------------------------------------------------- items
def dosa(uid, c):
    b = plate(200, 190, 165, 72, uid)
    b += f'<path d="M62 196 C105 118 262 104 346 150 C350 168 336 178 300 180 C220 188 120 206 62 196Z" fill="{c["main"]}"/>'
    b += f'<path d="M62 196 C105 118 262 104 346 150" fill="none" stroke="#b9772b" stroke-width="4" stroke-linecap="round" opacity=".55"/>'
    b += '<path d="M96 178 C150 140 250 128 322 152" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".25"/>'
    b += '<ellipse cx="66" cy="194" rx="16" ry="11" fill="#e9b824"/>'
    b += dots([(160, 160), (210, 150), (250, 158), (190, 172), (280, 166), (130, 178), (230, 172)], "#b9772b", 3, .5)
    b += katori(96, 78, "#f2f5ee", uid, 30, 18, '<circle cx="90" cy="76" r="3" fill="#2e7d32"/>')
    b += katori(176, 62, "#d84a2f", uid, 30, 18)
    b += katori(262, 76, "#c8741a", uid, 34, 20, dots([(255, 74), (270, 80), (262, 70)], "#7a3b0a", 3, .7))
    return b


def idli(uid, c):
    b = plate(200, 195, 168, 70, uid)
    for cx, cy in [(135, 190), (225, 186), (180, 150)]:
        b += shadow(cx + 4, cy + 20, 44, 12)
        b += f'<ellipse cx="{cx}" cy="{cy + 8}" rx="44" ry="22" fill="#e9e3d3"/>'
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="44" ry="26" fill="#fffaf0"/>'
        b += f'<ellipse cx="{cx}" cy="{cy - 2}" rx="26" ry="14" fill="#fff" opacity=".8"/>'
    b += katori(310, 120, "#d2691e", uid, 40, 24, dots([(300, 118), (318, 124), (310, 112), (322, 116)], "#6d2c06", 3.5, .7))
    b += katori(80, 118, "#eef5e6", uid, 32, 19, '<circle cx="74" cy="116" r="3" fill="#43a047"/><circle cx="88" cy="120" r="2.5" fill="#c62828"/>')
    return b


def pongal(uid, c):
    b = bowl(200, 150, 120, 80, "#cfd8dc", "#f6e7b4", uid)
    b += '<path d="M105 152 Q200 70 295 152Z" fill="#f4dc8c"/>'
    b += '<ellipse cx="200" cy="108" rx="26" ry="10" fill="#ffd54f"/>'
    b += dots([(150, 138), (180, 126), (225, 128), (255, 140), (200, 118), (170, 146), (235, 148)], "#5d4037", 3.5, .8)
    b += dots([(210, 134), (160, 130), (245, 130)], "#2e7d32", 3, .8)
    return b


def poori(uid, c):
    b = plate(200, 195, 168, 70, uid)
    for cx, cy, r in [(130, 190, 50), (230, 180, 52), (180, 150, 46)]:
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{r * 0.62}" fill="#d58a2d"/>'
        b += f'<ellipse cx="{cx}" cy="{cy - 4}" rx="{r - 5}" ry="{r * 0.62 - 5}" fill="#f0b45a"/>'
        b += f'<ellipse cx="{cx - 10}" cy="{cy - 10}" rx="{r * 0.4}" ry="{r * 0.18}" fill="#fff" opacity=".28"/>'
    b += katori(318, 118, "#d9a21b", uid, 42, 24, dots([(306, 116), (322, 124), (330, 112)], "#7a4a08", 4, .8))
    return b


def vada(uid, c):
    b = plate(200, 195, 168, 70, uid)
    for cx, cy in [(130, 192), (225, 186), (180, 148)]:
        b += f'<ellipse cx="{cx}" cy="{cy}" rx="46" ry="30" fill="#b4701f"/>'
        b += f'<ellipse cx="{cx}" cy="{cy - 3}" rx="42" ry="26" fill="#d99a3e"/>'
        b += f'<ellipse cx="{cx}" cy="{cy - 2}" rx="13" ry="8" fill="#f9f4e6"/>'
        b += dots([(cx - 24, cy - 8), (cx + 22, cy - 6), (cx + 6, cy + 14), (cx - 14, cy + 12)], "#9a5a12", 2.5, .6)
    b += katori(320, 112, "#2e7d32", uid, 36, 21)
    return b


def meals(uid, c):
    b = shadow(206, 252, 170, 22)
    b += f'<ellipse cx="200" cy="160" rx="176" ry="112" fill="url(#steel{uid})"/>'
    b += '<ellipse cx="200" cy="160" rx="156" ry="98" fill="#fbfcfc"/>'
    b += '<path d="M155 120 Q215 70 270 125 Q250 160 200 162 Q150 160 155 120Z" fill="#fffdf6" stroke="#e7e2d0" stroke-width="2"/>'
    b += dots([(190, 115), (220, 112), (205, 130), (240, 128), (175, 135)], "#f3eddc", 5)
    b += katori(100, 120, "#c0392b", uid, 30, 18)
    b += katori(110, 198, "#e0a526", uid, 30, 18)
    b += katori(200, 218, "#6a9a2d", uid, 30, 18)
    b += katori(292, 200, "#f2eee3", uid, 28, 17)
    b += '<path d="M268 92 Q320 82 330 130 Q300 150 268 128Z" fill="#e4c07a" opacity=".9"/>'
    return b


def biryani(uid, c):
    non_veg = c.get("nonveg", False)
    b = bowl(200, 140, 130, 90, "#8d6e63", "#e7b04a", uid, rim="#a1887f")
    b += f'<path d="M98 146 Q200 38 302 146Z" fill="{c["main"]}"/>'
    pts = [(150, 120), (185, 96), (225, 100), (255, 122), (210, 120), (170, 132), (240, 138), (200, 84)]
    b += dots(pts, "#fff3c4", 4, .85) + dots([(165, 110), (235, 112), (205, 108)], "#d35400", 4, .85)
    if non_veg:
        b += '<path d="M236 84 q26 -34 50 -6 q6 22 -16 30 q-24 8 -34 -24Z" fill="#8d4a1b"/><rect x="278" y="70" width="12" height="26" rx="6" fill="#f5e9d4" transform="rotate(30 284 83)"/>'
    else:
        b += '<rect x="226" y="84" width="22" height="20" rx="4" fill="#f4c26b"/><rect x="170" y="88" width="20" height="18" rx="4" fill="#f4c26b"/>'
    b += '<circle cx="200" cy="76" r="8" fill="#2e7d32"/><circle cx="188" cy="82" r="6" fill="#43a047"/><circle cx="214" cy="82" r="6" fill="#43a047"/>'
    return b


def curdrice(uid, c):
    b = bowl(200, 150, 118, 76, "#cfd8dc", "#fffdf7", uid)
    b += '<path d="M110 152 Q200 76 290 152Z" fill="#fffef8"/>'
    b += dots([(170, 128), (200, 112), (230, 126), (215, 140), (185, 144), (245, 142)], "#d81b60", 5, .9)
    b += dots([(190, 120), (220, 118)], "#2e7d32", 4)
    b += '<path d="M255 108 q20 -4 24 12" fill="none" stroke="#c62828" stroke-width="5" stroke-linecap="round"/>'
    return b


def friedrice(uid, c):
    b = plate(200, 190, 168, 72, uid)
    b += f'<path d="M90 194 Q200 70 310 194 Q200 232 90 194Z" fill="{c["main"]}"/>'
    pts = [(150, 160), (190, 136), (230, 142), (262, 168), (210, 168), (172, 182), (250, 190), (205, 118)]
    b += dots(pts, "#fff5cf", 4.5, .85)
    b += dots([(165, 150), (240, 158), (200, 150), (180, 172)], "#e65100", 5, .9) + dots([(220, 130), (150, 176), (255, 178)], "#2e7d32", 4.5, .9)
    b += dots([(190, 160), (230, 176)], "#fbc02d", 4.5)
    return b


def noodles(uid, c):
    b = bowl(200, 150, 126, 84, "#ef5350", "#b9722e", uid, rim="#fafafa")
    b += f'<path d="M104 152 Q200 50 296 152Z" fill="{c["main"]}"/>'
    for i, (x, y) in enumerate([(130, 140), (160, 112), (200, 96), (240, 112), (270, 140), (200, 128), (170, 144), (232, 146)]):
        b += f'<path d="M{x - 24} {y} q12 -16 24 0 t24 0" fill="none" stroke="#f3cf7a" stroke-width="5" stroke-linecap="round" opacity=".9"/>'
    b += dots([(180, 124), (220, 118), (150, 130), (250, 130)], "#e53935", 5) + dots([(200, 108), (240, 138)], "#43a047", 5)
    b += '<rect x="212" y="30" width="6" height="110" rx="3" fill="#8d4b1f" transform="rotate(18 215 80)"/><rect x="226" y="30" width="6" height="110" rx="3" fill="#a05a26" transform="rotate(26 229 80)"/>'
    return b


def burger(uid, c):
    meat = "#8d4b1f" if not c.get("chicken") else "#d8993f"
    b = shadow(206, 262, 130, 16)
    b += f'<path d="M80 150 Q80 52 200 52 Q320 52 320 150Z" fill="#e5a14a"/>'
    b += '<path d="M104 106 Q150 62 220 66" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" opacity=".25"/>'
    b += dots([(150, 82), (190, 72), (232, 80), (268, 96), (130, 104), (210, 98)], "#fff3d6", 3.5)
    b += '<path d="M70 152 q20 -16 40 0 t40 0 t40 0 t40 0 t40 0 t40 0 V164 H70Z" fill="#6aa84f"/>'
    b += '<path d="M76 166 H324 L306 180 L290 166 L270 182 L250 166 L230 182 L210 166 L190 182 L170 166 L150 182 L130 166 L110 182 L94 166Z" fill="#fbc02d"/>'
    b += '<rect x="82" y="180" width="236" height="14" rx="5" fill="#e53935"/>'
    b += f'<rect x="76" y="192" width="248" height="28" rx="14" fill="{meat}"/>'
    b += '<path d="M78 226 H322 Q322 262 290 262 H110 Q78 262 78 226Z" fill="#d8903a"/>'
    return b


def fries(uid, c):
    b = shadow(206, 264, 100, 14)
    for i, (x, h, r) in enumerate([(130, 120, -12), (156, 150, -6), (182, 168, 0), (208, 150, 5), (234, 136, 10), (258, 112, 16), (170, 132, -3), (222, 160, 3)]):
        b += f'<rect x="{x}" y="{150 - h * 0.7}" width="16" height="{h}" rx="4" fill="{"#f6c244" if i % 2 else "#ecb52f"}" transform="rotate({r} {x + 8} 190)"/>'
    b += '<path d="M112 168 L290 168 L274 262 H128Z" fill="#e53935"/>'
    b += '<path d="M112 168 L290 168 L286 186 H116Z" fill="#c62828"/>'
    b += '<circle cx="200" cy="222" r="26" fill="#fff3e0"/><path d="M186 224 q14 -22 28 0 q-14 14 -28 0Z" fill="#e53935"/>'
    return b


def samosa(uid, c):
    b = plate(200, 200, 160, 64, uid)
    for cx, cy, r in [(140, 178, -8), (250, 170, 8)]:
        b += f'<g transform="rotate({r} {cx} {cy})"><path d="M{cx - 64} {cy + 40} L{cx} {cy - 64} L{cx + 64} {cy + 40}Z" fill="#c9852f"/>'
        b += f'<path d="M{cx - 54} {cy + 34} L{cx} {cy - 50} L{cx + 54} {cy + 34}Z" fill="#e3a84d"/>'
        b += f'<path d="M{cx - 30} {cy + 8} Q{cx} {cy - 6} {cx + 30} {cy + 8}" fill="none" stroke="#b86f1d" stroke-width="3" opacity=".6"/></g>'
    b += katori(316, 112, "#2e7d32", uid, 34, 20) + katori(84, 112, "#b3261e", uid, 30, 18)
    return b


def puff(uid, c):
    b = plate(200, 200, 160, 64, uid)
    b += '<path d="M90 190 Q90 104 200 104 Q310 104 310 190 Q310 222 200 222 Q90 222 90 190Z" fill="#cf8b2d"/>'
    b += '<path d="M104 188 Q104 120 200 120 Q296 120 296 188 Q296 206 200 206 Q104 206 104 188Z" fill="#f0b95c"/>'
    for x in (130, 160, 190, 220, 250):
        b += f'<path d="M{x} 128 q-10 38 4 70" fill="none" stroke="#c4802a" stroke-width="3" opacity=".5" stroke-linecap="round"/>'
    b += '<ellipse cx="170" cy="138" rx="46" ry="9" fill="#fff" opacity=".3"/>'
    if c.get("egg"):
        b += '<ellipse cx="318" cy="120" rx="34" ry="22" fill="#fff"/><circle cx="318" cy="120" r="10" fill="#fbc02d"/>'
    return b


def sandwich(uid, c):
    b = shadow(206, 264, 140, 14)
    for cx, cy, z in [(150, 170, 0), (250, 150, 1)]:
        b += f'<path d="M{cx - 80} {cy + 60} L{cx + 80} {cy + 60} L{cx} {cy - 70}Z" fill="#e9c58a"/>'
        b += f'<path d="M{cx - 70} {cy + 52} L{cx + 70} {cy + 52} L{cx} {cy - 54}Z" fill="#f7e3b8"/>'
        b += f'<path d="M{cx - 66} {cy + 44} L{cx + 66} {cy + 44} L{cx} {cy - 44}Z" fill="#fff" opacity=".2"/>'
        b += f'<path d="M{cx - 70} {cy + 52} L{cx + 70} {cy + 52} L{cx + 60} {cy + 38} L{cx - 60} {cy + 38}Z" fill="#6aa84f"/>'
        b += f'<path d="M{cx - 60} {cy + 38} L{cx + 60} {cy + 38} L{cx + 52} {cy + 26} L{cx - 52} {cy + 26}Z" fill="{c["main"]}"/>'
        b += f'<path d="M{cx - 52} {cy + 26} L{cx + 52} {cy + 26} L{cx + 44} {cy + 14} L{cx - 44} {cy + 14}Z" fill="#e53935"/>'
    return b


def filter_coffee(uid, c):
    """South Indian steel tumbler resting in a dabarah."""
    b = shadow(208, 262, 140, 16)
    # dabarah (wide shallow steel cup)
    b += '<path d="M92 196 Q96 250 200 254 Q304 250 308 196Z" fill="url(#steel%s)"/>' % uid
    b += '<ellipse cx="200" cy="196" rx="108" ry="26" fill="#eceff1"/><ellipse cx="200" cy="198" rx="94" ry="18" fill="%s"/>' % c["main"]
    b += '<ellipse cx="170" cy="194" rx="40" ry="6" fill="#fff" opacity=".25"/>'
    # tumbler
    b += '<path d="M150 70 L162 214 Q200 228 238 214 L250 70Z" fill="url(#steel%s)"/>' % uid
    b += '<ellipse cx="200" cy="70" rx="50" ry="13" fill="#f4f7f8"/><ellipse cx="200" cy="72" rx="43" ry="9" fill="%s"/>' % c["main"]
    b += '<ellipse cx="200" cy="70" rx="26" ry="4" fill="#fff" opacity=".55"/>'
    b += '<path d="M160 100 L167 190" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity=".6"/>'
    b += '<path d="M156 128 H244 M158 160 H242" stroke="#b0bec5" stroke-width="2.5" opacity=".7"/>'
    b += '<path d="M178 44 q-12 -16 0 -30 M204 42 q-12 -16 0 -30 M230 44 q-12 -16 0 -30" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".7"/>'
    return b


def tea(uid, c):
    b = shadow(204, 258, 120, 14)
    b += '<ellipse cx="190" cy="236" rx="112" ry="26" fill="#fff"/><ellipse cx="190" cy="232" rx="92" ry="18" fill="#eceff1"/>'
    b += '<path d="M120 112 L136 228 H244 L260 112Z" fill="#ffffff" opacity=".9"/>'
    b += f'<path d="M126 142 L137 226 H243 L254 142Z" fill="{c["main"]}"/>'
    b += '<ellipse cx="190" cy="142" rx="64" ry="11" fill="#e2a15b"/><ellipse cx="190" cy="138" rx="60" ry="8" fill="#f5e0c0"/>'
    b += '<path d="M260 140 q50 -6 44 34 q-6 32 -48 28" fill="none" stroke="#fff" stroke-width="12" stroke-linecap="round"/>'
    b += '<path d="M160 90 q-14 -22 0 -38 M190 88 q-14 -22 0 -38 M220 90 q-14 -22 0 -38" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" opacity=".75"/>'
    return b


def tall_glass(uid, c):
    b = shadow(208, 268, 80, 12)
    liquid, top = c["main"], c.get("top", "#ffffff")
    b += '<path d="M138 56 L152 252 Q200 266 248 252 L262 56Z" fill="#ffffff" opacity=".55"/>'
    b += f'<path d="M144 90 L155 248 Q200 260 245 248 L256 90Z" fill="{liquid}"/>'
    b += f'<ellipse cx="200" cy="90" rx="56" ry="11" fill="{top}" opacity=".9"/>'
    b += '<path d="M156 110 L163 232" stroke="#fff" stroke-width="7" stroke-linecap="round" opacity=".45"/>'
    b += dots([(186, 150), (214, 176), (196, 208), (222, 130), (178, 190)], "#fff", 4, .5)
    if c.get("straw"):
        b += f'<rect x="206" y="22" width="9" height="150" rx="4" fill="{c["straw"]}" transform="rotate(10 210 90)"/>'
    if c.get("lime"):
        b += '<circle cx="268" cy="70" r="32" fill="#8bc34a"/><circle cx="268" cy="70" r="26" fill="#dcedc8"/><path d="M268 70 L268 46 M268 70 L291 62 M268 70 L291 80 M268 70 L268 94 M268 70 L245 80 M268 70 L245 62" stroke="#aed581" stroke-width="3"/>'
    if c.get("mango"):
        b += '<path d="M262 56 q40 -10 36 28 q-20 20 -44 4Z" fill="#ffb300"/><path d="M270 60 q22 -2 24 18" fill="none" stroke="#fff" stroke-width="4" opacity=".5"/>'
    if c.get("cream"):
        b += '<path d="M160 72 q40 -52 80 0 q-6 18 -40 18 q-34 0 -40 -18Z" fill="#fffaf2"/><circle cx="200" cy="46" r="6" fill="#6d4c41"/>'
    return b


def gulab_jamun(uid, c):
    b = bowl(200, 160, 126, 74, "#cfd8dc", "#b97a1b", uid)
    for cx, cy in [(158, 150), (200, 140), (244, 152)]:
        b += f'<circle cx="{cx}" cy="{cy}" r="34" fill="#5a2a12"/><circle cx="{cx - 9}" cy="{cy - 10}" r="10" fill="#fff" opacity=".25"/>'
    b += dots([(150, 170), (210, 174), (250, 168)], "#e0a43a", 3)
    b += '<path d="M180 120 q20 -12 40 0" fill="none" stroke="#ffd54f" stroke-width="4" stroke-linecap="round"/>'
    return b


def icecream(uid, c):
    b = shadow(208, 266, 90, 12)
    b += '<path d="M108 156 H292 L262 262 H138Z" fill="#fff" opacity=".9"/><path d="M114 176 H286 L272 262 H128Z" fill="#e8f0f6"/>'
    cols = c.get("scoops", ["#f8bbd0", "#fff3e0", "#8d5a3b"])
    for (cx, cy), col in zip([(150, 140), (250, 140), (200, 102)], cols):
        b += f'<circle cx="{cx}" cy="{cy}" r="44" fill="{col}"/><ellipse cx="{cx - 14}" cy="{cy - 18}" rx="14" ry="8" fill="#fff" opacity=".35"/>'
    b += '<circle cx="200" cy="52" r="10" fill="#d81b60"/><path d="M200 44 q6 -20 18 -22" stroke="#2e7d32" stroke-width="3" fill="none"/>'
    b += dots([(170, 96), (214, 120), (240, 150), (136, 150), (200, 150)], "#6d4c41", 3)
    return b


def brownie(uid, c):
    b = plate(200, 196, 160, 64, uid)
    b += '<path d="M118 192 L200 140 L286 176 L204 226Z" fill="#3e2112"/><path d="M118 192 L204 226 L204 246 L118 212Z" fill="#2a160a"/><path d="M204 226 L286 176 L286 198 L204 246Z" fill="#33190c"/>'
    b += '<path d="M130 188 q30 -6 40 8 q20 14 50 -6 q20 -10 40 4" fill="none" stroke="#fff3e0" stroke-width="5" stroke-linecap="round" opacity=".8"/>'
    b += dots([(160, 182), (200, 176), (240, 186), (210, 200), (170, 198)], "#8d5a3b", 4, .9)
    b += '<circle cx="286" cy="124" r="22" fill="#fff3e0"/><circle cx="286" cy="124" r="22" fill="#f8bbd0" opacity=".5"/>'
    return b


def payasam(uid, c):
    b = bowl(200, 150, 116, 74, "#b0bec5", "#f6e2a9", uid)
    b += '<ellipse cx="200" cy="152" rx="104" ry="24" fill="#f2d47c"/>'
    b += dots([(150, 150), (180, 156), (214, 150), (244, 156), (200, 144), (170, 142), (232, 142)], "#e0a43a", 5)
    b += dots([(160, 158), (228, 160), (196, 160)], "#6d4c41", 3.5, .8)
    return b


def placeholder(uid, c):
    b = plate(200, 170, 150, 64, uid)
    b += '<path d="M150 150 q50 -70 100 0" fill="#ff9800"/><circle cx="200" cy="120" r="8" fill="#ffd54f"/>'
    return b


KINDS = {
    "dosa": dosa, "idli": idli, "pongal": pongal, "poori": poori, "vada": vada,
    "meals": meals, "biryani": biryani, "curdrice": curdrice, "friedrice": friedrice,
    "noodles": noodles, "burger": burger, "fries": fries, "samosa": samosa, "puff": puff,
    "sandwich": sandwich, "coffee": filter_coffee, "tea": tea, "glass": tall_glass,
    "gulab": gulab_jamun, "icecream": icecream, "brownie": brownie, "payasam": payasam,
    "placeholder": placeholder,
}


def render(kind, bg, colors, uid):
    body = KINDS[kind](uid, colors)
    return _wrap(bg[0], bg[1], body, uid)
