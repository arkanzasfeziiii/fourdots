# Four Dots Café Bakery — فوردات

Website, rebuilt logo and menu QR code for Four Dots Café Bakery, Saadat Abad, Tehran.

- Live site: https://arkanzasfeziiii.github.io/fourdots/
- Menu (QR target): https://arkanzasfeziiii.github.io/fourdots/menu/
- Instagram: [@fourdots_bakery](https://www.instagram.com/fourdots_bakery/)

## Layout

| Path | What |
|---|---|
| `docs/` | Built site, served by GitHub Pages (branch `main`, folder `/docs`) |
| `src/` | Page sources: `menu.json` (menu data), `style.css`, `app.js`, `partials/map.svg` |
| `brand/` | Logo master (layered SVG), colour variants, PNG/PDF exports, QR codes |
| `tools/` | Build scripts |

## Editing the menu

Edit `src/menu.json`, then run `python tools/build_site.py`.

- Add a price: `"price": 185000` (toman). Items without a price show none.
- Hide an item: `"available": false`.
- New photo: put a square image in `docs/assets/img/menu/<name>.webp` and set `"img": "<name>"`.

## Rebuilding everything

Requires Python 3.11+, `fonttools`, `qrcode`, `zxing-cpp`, `Pillow`, and Google Chrome (used headless to render PNG/PDF).

```
python tools/build_logo.py      # logo SVGs
python tools/export_brand.py    # PNG/PDF renditions
python tools/build_qr.py https://arkanzasfeziiii.github.io/fourdots/menu/
python tools/build_map.py       # street map from tools/osm_area.json
python tools/build_site.py      # docs/
```

`build_qr.py` decodes every QR it writes and fails if any variant doesn't scan.

## Moving to a custom domain

1. Buy the domain (e.g. `fourdots.ir`) and add a `CNAME` record pointing to `arkanzasfeziiii.github.io`.
2. Repo Settings → Pages → Custom domain → enter it, enable HTTPS.
3. `python tools/build_site.py --site https://fourdots.ir/` and regenerate the QR with `https://fourdots.ir/menu/`.

Once a custom domain is set, GitHub redirects the old `github.io` addresses to it automatically, so QR codes printed with the `github.io` URL keep working.

## Credits

Map data © OpenStreetMap contributors (ODbL). Persian type: Vazirmatn (SIL OFL). Menu photos from the café's existing digital menu.
