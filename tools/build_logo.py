"""Rebuild the Four Dots / Cafe Bakery logo as a clean, layered vector.

Outputs (brand/):
  fourdots-logo-master.svg     layered master (Inkscape/Illustrator layers, outlined type)
  fourdots-logo-{variant}.svg  colour variants, stacked lockup
  fourdots-emblem-{variant}.svg  emblem only
  fourdots-wordmark-{variant}.svg  wordmark only
"""
import math
import pathlib
import sys

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "brand"
OUT.mkdir(exist_ok=True)

FONT = TTFont(r"C:\Windows\Fonts\Candara.ttf")
GS = FONT.getGlyphSet()
CMAP = FONT.getBestCmap()
UPM = FONT["head"].unitsPerEm
XH = FONT["OS/2"].sxHeight
CAP = FONT["OS/2"].sCapHeight

PALETTES = {
    # name: (dots/text, accent marks)
    "forest": ("#123F35", "#C8432F"),
    "ink": ("#14201C", "#14201C"),
    "cream": ("#F7F3EA", "#F7F3EA"),
    "cream-accent": ("#F7F3EA", "#E2674F"),
    "sage": ("#7F9A86", "#7F9A86"),
}


def f(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- type
def glyph_path(ch, x, baseline, size):
    s = size / UPM
    name = CMAP[ord(ch)]
    pen = SVGPathPen(GS, ntos=f)
    GS[name].draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
    return pen.getCommands(), GS[name].width * s


def glyph_bounds(ch, x, baseline, size):
    from fontTools.pens.boundsPen import BoundsPen
    s = size / UPM
    bp = BoundsPen(GS)
    GS[CMAP[ord(ch)]].draw(bp)
    x0, y0, x1, y1 = bp.bounds
    return x + x0 * s, baseline - y1 * s, x + x1 * s, baseline - y0 * s


def kern(a, b):
    """Pair kerning from GPOS is fiddly; manual optical pairs instead."""
    table = {("F", "o"): -0.045, ("o", "r"): 0.0, ("d", "o"): -0.005, ("o", "t"): -0.01, ("t", "s"): 0.005,
             ("C", "a"): -0.01, ("B", "a"): -0.005, ("k", "e"): -0.01, ("r", "y"): -0.015, ("e", "r"): -0.005}
    return table.get((a, b), 0.0)


def set_text(text, size, baseline, cx, tracking=0.0):
    """Return list of (char, path, x, adv) centred on cx."""
    s = size / UPM
    xs, x = [], 0.0
    for i, ch in enumerate(text):
        xs.append(x)
        adv = GS[CMAP[ord(ch)]].width * s
        x += adv + tracking * size
        if i + 1 < len(text):
            x += kern(ch, text[i + 1]) * size
    total = x - tracking * size
    left = cx - total / 2
    out = []
    for ch, gx in zip(text, xs):
        if ch == " ":
            out.append((ch, "", left + gx))
            continue
        d, _ = glyph_path(ch, left + gx, baseline, size)
        out.append((ch, d, left + gx))
    return out, left, left + total


# ---------------------------------------------------------------- emblem
R = 100.0
GAP = 34.0
CX0, CY0 = 500.0, 0.0  # emblem centre x; top y set below
STEP = 2 * R + GAP


def bean_dot(cx, cy, r):
    """Dot split by an S-shaped coffee-bean seam, as two closed halves."""
    seam = 0.105 * r      # half width of the seam at the ends
    tilt = 0.03 * r       # top of seam slightly right of centre
    # end points of each seam edge on the circle
    def on_circle(x, top):
        dx = x - cx
        dy = math.sqrt(r * r - dx * dx)
        return (x, cy - dy if top else cy + dy)

    tl = on_circle(cx + tilt - seam, True)
    tr = on_circle(cx + tilt + seam, True)
    bl = on_circle(cx - tilt - seam * 0.85, False)
    br = on_circle(cx - tilt + seam * 0.85, False)
    # S-curve control points (shared shape, offset per edge)
    c1 = (cx - 0.30 * r, cy - 0.28 * r)
    c2 = (cx + 0.34 * r, cy + 0.26 * r)
    mid = 0.62  # seam slightly narrower in the middle
    def ctrl(c, off):
        return (c[0] + off * mid, c[1])

    left = (f"M{f(tl[0])} {f(tl[1])}A{f(r)} {f(r)} 0 0 0 {f(bl[0])} {f(bl[1])}"
            f"C{f(ctrl(c2, -seam)[0])} {f(c2[1])} {f(ctrl(c1, -seam)[0])} {f(c1[1])} {f(tl[0])} {f(tl[1])}Z")
    right = (f"M{f(tr[0])} {f(tr[1])}C{f(ctrl(c1, seam)[0])} {f(c1[1])} {f(ctrl(c2, seam)[0])} {f(c2[1])} {f(br[0])} {f(br[1])}"
             f"A{f(r)} {f(r)} 0 0 0 {f(tr[0])} {f(tr[1])}Z")
    return left, right


def emblem(top):
    cxs = (CX0 - STEP / 2, CX0 + STEP / 2)
    cys = (top + R, top + R + STEP)
    l, r = bean_dot(cxs[0], cys[0], R)
    return {
        "bean": (l, r),
        "dots": [(cxs[1], cys[0]), (cxs[0], cys[1]), (cxs[1], cys[1])],
        "bottom": cys[1] + R,
    }


# ---------------------------------------------------------------- lockup
def build(variant, parts=("emblem", "wordmark", "descriptor"), layered=False, editable_text=False):
    ink, accent = PALETTES[variant]
    E_TOP = 60.0
    em = emblem(E_TOP)

    WM_SIZE = 150.0
    wm_base = em["bottom"] + 0.72 * WM_SIZE + XH * WM_SIZE / UPM
    word, wl, wr = set_text("For dots", WM_SIZE, wm_base, CX0)
    # positions of o, r, s for the correction marks
    o1 = glyph_bounds("o", word[1][2], wm_base, WM_SIZE)
    rr = glyph_bounds("r", word[2][2], wm_base, WM_SIZE)
    sb = glyph_bounds("s", word[7][2], wm_base, WM_SIZE)
    stem = 0.085 * WM_SIZE

    # inserted "u": smaller, sitting above the o/r join
    U_SIZE = WM_SIZE * 0.56
    ub = glyph_bounds("u", 0, 0, U_SIZE)
    gap_x = (o1[2] + rr[0]) / 2 + 2
    u_x = gap_x - (ub[0] + ub[2]) / 2
    u_base = wm_base - XH * WM_SIZE / UPM - 0.29 * WM_SIZE
    u_d, _ = glyph_path("u", u_x, u_base, U_SIZE)

    # caret: two soft strokes rising from a point between o and r
    xh_top = wm_base - XH * WM_SIZE / UPM
    tip = (gap_x, xh_top + 0.06 * WM_SIZE)
    arm = 0.21 * WM_SIZE
    lft = (gap_x - arm, xh_top - 0.21 * WM_SIZE)
    rgt = (gap_x + arm, xh_top - 0.21 * WM_SIZE)
    caret = (f"M{f(lft[0])} {f(lft[1])}C{f(gap_x - arm * 0.35)} {f(lft[1] + 0.02 * WM_SIZE)} {f(gap_x - 0.02 * WM_SIZE)} {f(tip[1] - 0.10 * WM_SIZE)} {f(tip[0])} {f(tip[1])}"
             f"M{f(rgt[0])} {f(rgt[1])}C{f(gap_x + arm * 0.35)} {f(rgt[1] + 0.02 * WM_SIZE)} {f(gap_x + 0.02 * WM_SIZE)} {f(tip[1] - 0.10 * WM_SIZE)} {f(tip[0])} {f(tip[1])}")

    # strike-out X over the final s
    pad = 0.05 * WM_SIZE
    x0, y0, x1, y1 = sb[0] - pad * 0.6, sb[1] - pad, sb[2] + pad * 0.6, sb[3] + pad * 0.5
    strike = f"M{f(x0)} {f(y0)}L{f(x1)} {f(y1)}M{f(x1)} {f(y0)}L{f(x0)} {f(y1)}"

    DS = WM_SIZE * 0.50
    d_base = wm_base + 0.78 * WM_SIZE
    desc, dl, dr = set_text("Café Bakery", DS, d_base, CX0, tracking=0.035)

    # bounding box per part set
    ys = []
    if "emblem" in parts:
        ys += [E_TOP, em["bottom"]]
    if "wordmark" in parts:
        ys += [u_base - (ub[3] - ub[1]) - 4, wm_base + 0.25 * WM_SIZE]
    if "descriptor" in parts:
        ys += [d_base - CAP * DS / UPM - 30, d_base + 0.24 * DS]
    margin = 60
    top, bottom = min(ys) - margin, max(ys) + margin
    xs = []
    if "emblem" in parts:
        xs += [CX0 - STEP / 2 - R, CX0 + STEP / 2 + R]
    if "wordmark" in parts:
        xs += [wl - 6, x1 + 6]
    if "descriptor" in parts:
        xs += [dl, dr]
    left, right = min(xs) - margin, max(xs) + margin
    w, h = right - left, bottom - top

    L = 'inkscape:groupmode="layer" inkscape:label' if layered else 'data-name'
    g = []
    if "emblem" in parts:
        bl, br = em["bean"]
        circles = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(R)}"/>' for x, y in em["dots"])
        g.append(f'<g id="emblem" {L}="01 Emblem - four dots" fill="{ink}">'
                 f'<g id="dot-bean" data-name="bean dot"><path d="{bl}"/><path d="{br}"/></g>{circles}</g>')
    if "wordmark" in parts:
        letters = "".join(f'<path data-name="{c}" d="{d}"/>' for c, d, _ in word if d)
        g.append(f'<g id="wordmark" {L}="02 Wordmark - For dots" fill="{ink}">{letters}</g>')
        g.append(f'<g id="correction" {L}="03 Correction - u, caret, strike" fill="none" stroke="{accent}" stroke-linecap="round" stroke-linejoin="round">'
                 f'<path data-name="u" d="{u_d}" fill="{accent}" stroke="none"/>'
                 f'<path data-name="caret" d="{caret}" stroke-width="{f(stem * 0.62)}"/>'
                 f'<path data-name="strike" d="{strike}" stroke-width="{f(stem * 0.42)}"/></g>')
    if "descriptor" in parts:
        letters = "".join(f'<path data-name="{c}" d="{d}"/>' for c, d, _ in desc if d)
        g.append(f'<g id="descriptor" {L}="04 Descriptor - Cafe Bakery" fill="{ink}">{letters}</g>')
    if editable_text:
        g.append(f'<g id="live-text" {L}="99 Live text (hidden, for editing)" style="display:none" fill="{ink}" font-family="Candara, Calibri, sans-serif">'
                 f'<text x="{f(CX0)}" y="{f(wm_base)}" font-size="{f(WM_SIZE)}" text-anchor="middle">For dots</text>'
                 f'<text x="{f(CX0)}" y="{f(d_base)}" font-size="{f(DS)}" text-anchor="middle" letter-spacing="{f(0.035 * DS)}">Café Bakery</text></g>')

    ns = ' xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape"' if layered else ""
    title = "Four Dots Café Bakery"
    return (f'<svg xmlns="http://www.w3.org/2000/svg"{ns} viewBox="{f(left)} {f(top)} {f(w)} {f(h)}" '
            f'width="{f(w)}" height="{f(h)}" role="img" aria-label="{title}"><title>{title}</title>'
            + "".join(g) + "</svg>\n")


def main():
    (OUT / "fourdots-logo-master.svg").write_text(build("forest", layered=True, editable_text=True), encoding="utf8")
    for v in PALETTES:
        (OUT / f"fourdots-logo-{v}.svg").write_text(build(v), encoding="utf8")
        (OUT / f"fourdots-emblem-{v}.svg").write_text(build(v, parts=("emblem",)), encoding="utf8")
        (OUT / f"fourdots-wordmark-{v}.svg").write_text(build(v, parts=("wordmark", "descriptor")), encoding="utf8")
    print("ok", sorted(p.name for p in OUT.glob("*.svg")))


if __name__ == "__main__":
    sys.exit(main())
