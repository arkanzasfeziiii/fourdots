"""Render SVG -> transparent PNG (and optional PDF) with headless Chrome.

usage: python render.py in.svg out.png WIDTH [bg]
       python render.py in.svg out.pdf
"""
import pathlib
import re
import subprocess
import sys
import tempfile

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"


def render(svg, out, width=2000, bg="transparent"):
    svg = pathlib.Path(svg).resolve()
    out = pathlib.Path(out).resolve()
    src = svg.read_text(encoding="utf8")
    m = re.search(r'viewBox="([-\d.]+) ([-\d.]+) ([\d.]+) ([\d.]+)"', src)
    vw, vh = float(m.group(3)), float(m.group(4))
    width = int(width)
    height = round(width * vh / vw)
    with tempfile.TemporaryDirectory() as td:
        page = pathlib.Path(td) / "p.html"
        if out.suffix == ".pdf":
            # 1 svg unit = 1 css px; page sized to the artwork, vectors preserved
            page.write_text(
                f"<!doctype html><style>@page{{size:{vw}px {vh}px;margin:0}}html,body{{margin:0}}"
                f"img{{display:block;width:{vw}px;height:{vh}px}}</style><img src='{svg.as_uri()}'>",
                encoding="utf8")
            args = [f"--print-to-pdf={out}", "--no-pdf-header-footer"]
        else:
            page.write_text(
                f"<!doctype html><style>html,body{{margin:0;background:{bg}}}"
                f"img{{display:block;width:{width}px;height:{height}px}}</style><img src='{svg.as_uri()}'>",
                encoding="utf8")
            args = [f"--screenshot={out}", f"--window-size={width},{height}",
                    "--default-background-color=00000000", "--hide-scrollbars"]
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files",
                        "--force-device-scale-factor=1", *args, page.as_uri()],
                       check=True, capture_output=True, timeout=90)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    render(a[0], a[1], *(a[2:]))
