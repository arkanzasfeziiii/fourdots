"""Export PNG/PDF renditions of every logo SVG, plus web icons for the site."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from render import render

ROOT = pathlib.Path(__file__).resolve().parents[1]
B = ROOT / "brand"
PNG = B / "png"; PDF = B / "pdf"; PNG.mkdir(exist_ok=True); PDF.mkdir(exist_ok=True)
for svg in sorted(B.glob("fourdots-*.svg")):
    if "master" in svg.name:
        continue
    render(svg, PNG / f"{svg.stem}.png", 3000 if "logo" in svg.name else 2000)
    if svg.stem.endswith(("forest", "ink")):
        render(svg, PDF / f"{svg.stem}.pdf")
print("ok", len(list(PNG.glob("*.png"))), "png,", len(list(PDF.glob("*.pdf"))), "pdf")
