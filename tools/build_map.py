"""Turn OSM street geometry around the cafe into a small, themeable SVG map.

Input : tools/osm_area.json  (Overpass `out tags geom`)
Output: site/partials/map.svg (inlined into index.html by build_site.py)
Data  : (c) OpenStreetMap contributors, ODbL -- attribution is shown on the page.
"""
import json
import math
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
PIN = (35.77266, 51.38297)          # 38th East x South Allameh Tabatabai corner
W, H = 1000, 640
SPAN_LON = 0.0118                   # horizontal extent in degrees

kx = W / SPAN_LON
ky = kx / math.cos(math.radians(PIN[0]))


def xy(lat, lon):
    return W / 2 + (lon - PIN[1]) * kx, H / 2 - (lat - PIN[0]) * ky


CLASS = {
    "trunk": "major", "trunk_link": "major", "primary": "major", "secondary": "major",
    "secondary_link": "major", "tertiary": "mid", "residential": "minor", "unclassified": "minor",
    "living_street": "minor", "service": "lane", "pedestrian": "lane", "footway": "foot",
}
ORDER = ["park", "foot", "lane", "minor", "mid", "major"]


def main():
    d = json.loads((ROOT / "tools" / "osm_area.json").read_text(encoding="utf8"))
    groups = {k: [] for k in ORDER}
    for e in d["elements"]:
        t = e["tags"]
        cls = "park" if t.get("leisure") == "park" else CLASS.get(t.get("highway"))
        if not cls or "geometry" not in e:
            continue
        pts = [xy(p["lat"], p["lon"]) for p in e["geometry"]]
        if all(not (-50 < x < W + 50 and -50 < y < H + 50) for x, y in pts):
            continue
        dpath = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        if cls == "park":
            dpath += "Z"
        groups[cls].append(dpath)

    body = "".join(f'<path class="m-{k}" d="{"".join(v)}"/>' for k, v in groups.items() if v)
    svg = (f'<svg class="map-svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" '
           f'role="img" aria-labelledby="map-title"><title id="map-title">نقشه محدوده کافه فوردات، سعادت‌آباد</title>'
           f'<g class="m-roads">{body}</g></svg>')
    out = ROOT / "src" / "partials"
    out.mkdir(parents=True, exist_ok=True)
    (out / "map.svg").write_text(svg, encoding="utf8")
    print("ok", {k: len(v) for k, v in groups.items()}, f"{len(svg) / 1024:.0f} KB")


if __name__ == "__main__":
    main()
