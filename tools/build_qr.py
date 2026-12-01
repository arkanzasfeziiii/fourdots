"""Branded QR code in the Four Dots packaging style: round modules joined into
pills, ring-and-dot finder eyes, the four-dot emblem in the centre, "menu" label.

usage: python build_qr.py URL [out_prefix]
Error correction is H (30%), so the centre emblem never costs readability.
Every output is decoded back with zxing-cpp before the script reports success.
"""
import pathlib
import sys

import qrcode
from qrcode.constants import ERROR_CORRECT_H

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_logo as L  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "brand" / "qr"
OUT.mkdir(parents=True, exist_ok=True)

STYLES = {
    # name: (foreground, background or None for transparent)
    "forest": ("#123F35", "#FFFFFF"),
    "forest-transparent": ("#123F35", None),
    "ink": ("#000000", "#FFFFFF"),
    "cream-on-forest": ("#F7F3EA", "#123F35"),
}


def f(v):
    return L.f(v)


def matrix(url):
    q = qrcode.QRCode(error_correction=ERROR_CORRECT_H, border=0)
    q.add_data(url)
    q.make(fit=True)
    return q.get_matrix(), q.version


def is_finder(r, c, n):
    return (r < 7 and c < 7) or (r < 7 and c >= n - 7) or (r >= n - 7 and c < 7)


def svg(url, fg, bg, label=True):
    m, ver = matrix(url)
    n = len(m)
    q = 4                       # quiet zone in modules (spec minimum)
    hole = 5.2                  # radius (modules) of the cleared centre
    c0 = n / 2

    def clear(r, c):
        return (r + 0.5 - c0) ** 2 + (c + 0.5 - c0) ** 2 < (hole + 0.35) ** 2

    on = lambda r, c: 0 <= r < n and 0 <= c < n and m[r][c] and not is_finder(r, c, n) and not clear(r, c)

    rad = 0.43
    parts = []
    for r in range(n):
        for c in range(n):
            if not on(r, c):
                continue
            x, y = c + 0.5, r + 0.5
            parts.append(f'<circle cx="{f(x)}" cy="{f(y)}" r="{rad}"/>')
            if on(r, c + 1):
                parts.append(f'<rect x="{f(x)}" y="{f(y - rad)}" width="1" height="{f(2 * rad)}"/>')
            if on(r + 1, c):
                parts.append(f'<rect x="{f(x - rad)}" y="{f(y)}" width="{f(2 * rad)}" height="1"/>')

    eyes = []
    for (r, c) in [(0, 0), (0, n - 7), (n - 7, 0)]:
        cx, cy = c + 3.5, r + 3.5
        eyes.append(f'<circle cx="{f(cx)}" cy="{f(cy)}" r="3" fill="none" stroke="{fg}" stroke-width="1"/>'
                    f'<circle cx="{f(cx)}" cy="{f(cy)}" r="1.55"/>')

    # centre emblem: the 2x2 dots with the bean seam, scaled into the hole
    em = L.emblem(0)
    span = 2 * L.R + L.STEP          # emblem width in logo units
    s = (hole * 2 * 0.74) / span
    tx = c0 - (L.CX0 - span / 2) * s
    ty = c0 - (span / 2) * s
    bl, br = em["bean"]
    dots = "".join(f'<circle cx="{f(x)}" cy="{f(y)}" r="{f(L.R)}"/>' for x, y in em["dots"])
    emblem = f'<g transform="translate({f(tx)} {f(ty)}) scale({s:.6f})"><path d="{bl}"/><path d="{br}"/>{dots}</g>'

    lab_h = 0
    label_svg = ""
    if label:
        size = 3.4
        word, wl, wr = L.set_text("menu", size, 0, 0, tracking=0.22)
        lab_h = 4.2
        paths = "".join(f'<path d="{d}"/>' for _, d, _ in word if d)
        label_svg = f'<g transform="translate({f(n / 2)} {f(n + 3.6)})">{paths}</g>'

    W = n + 2 * q
    H = n + 2 * q + lab_h
    bgrect = f'<rect x="{-q}" y="{-q}" width="{W}" height="{H}" fill="{bg}"/>' if bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{-q} {-q} {W} {f(H)}" width="{W * 20}" height="{f(H * 20)}" '
            f'shape-rendering="geometricPrecision"><title>Four Dots menu QR</title>{bgrect}'
            f'<g fill="{fg}">{"".join(parts)}{"".join(eyes)}{emblem}{label_svg}</g></svg>\n'), ver, n


def verify(png, url):
    import zxingcpp
    from PIL import Image
    im = Image.open(png).convert("RGBA")
    flat = Image.new("RGB", im.size, "white")
    flat.paste(im, mask=im.split()[3])
    for size in (im.size[0], 600, 300, 160):
        test = flat.resize((size, round(size * im.size[1] / im.size[0])))
        res = zxingcpp.read_barcodes(test)
        if not res or res[0].text != url:
            # dark-background variants: try inverted
            from PIL import ImageOps
            res = zxingcpp.read_barcodes(ImageOps.invert(test))
        assert res and res[0].text == url, f"decode failed for {png.name} at {size}px: {res}"


def main():
    url = sys.argv[1]
    from render import render
    for name, (fg, bg) in STYLES.items():
        for lab in (True, False):
            stem = f"fourdots-qr-{name}" + ("" if lab else "-nolabel")
            src, ver, n = svg(url, fg, bg, label=lab)
            p = OUT / f"{stem}.svg"
            p.write_text(src, encoding="utf8")
            png = render(p, OUT / f"{stem}.png", 2400)
            verify(png, url)
            if name == "forest" and lab:
                render(p, OUT / f"{stem}.pdf")
    print(f"ok version={ver} modules={n} url={url}")


if __name__ == "__main__":
    main()
