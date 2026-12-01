"""Assemble docs/ (GitHub Pages root) from src/ + brand/.

python tools/build_site.py            # build
Change SITE below (or pass --site URL) when a custom domain is attached.
"""
import html
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build_logo as L  # noqa: E402
from render import CHROME, render  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
SRC, DOCS, BRAND = ROOT / "src", ROOT / "docs", ROOT / "brand"
A = DOCS / "assets"

SITE = "https://arkanzasfeziiii.github.io/fourdots/"
if "--site" in sys.argv:
    SITE = sys.argv[sys.argv.index("--site") + 1].rstrip("/") + "/"

CAFE = {
    "name_fa": "فوردات",
    "name_en": "Four Dots Café Bakery",
    "address_fa": "تهران، سعادت‌آباد، علامه طباطبایی جنوبی، نبش خیابان ۳۸ شرقی",
    "address_short": "سعادت‌آباد، علامه طباطبایی جنوبی، نبش ۳۸ شرقی",
    "lat": 35.77266, "lon": 51.38297,
    "instagram": "https://www.instagram.com/fourdots_bakery/",
    "ig_handle": "fourdots_bakery",
}
LAT, LON = CAFE["lat"], CAFE["lon"]
MAPS = [
    ("نشان", "Neshan", "#0E68E8", "ن", f"https://neshan.org/maps/@{LAT},{LON},17.5z,0p"),
    ("بلد", "Balad", "#00B0A0", "ب", f"https://balad.ir/location?latitude={LAT}&longitude={LON}&zoom=17.5"),
    ("گوگل مپ", "Google Maps", "#2E7D32", "G", f"https://www.google.com/maps/search/?api=1&query={LAT},{LON}"),
    ("ویز", "Waze", "#33CCFF", "W", f"https://waze.com/ul?ll={LAT},{LON}&navigate=yes"),
]
FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")
esc = html.escape


# ------------------------------------------------------------------ svg bits
def inline_logo(variant="forest", parts=("emblem", "wordmark", "descriptor"), cls="", label="فوردات کافه بیکری"):
    s = L.build(variant, parts=parts)
    s = re.sub(r"<title>.*?</title>", "", s)
    s = re.sub(r' width="[\d.]+" height="[\d.]+"', "", s, count=1)
    s = s.replace('role="img" aria-label="Four Dots Café Bakery"', f'role="img" aria-label="{label}"' + (f' class="{cls}"' if cls else ""))
    s = s.replace('data-name="caret"', 'data-name="caret" pathLength="1"').replace('data-name="strike"', 'data-name="strike" pathLength="1"')
    for gid in ("emblem", "wordmark", "correction", "descriptor", "dot-bean"):   # ids must be unique per page
        s = s.replace(f'id="{gid}"', f'data-g="{gid}"' if cls != "hero__logo" else f'id="{gid}"')
    return s.strip()


def emblem_symbol_paths():
    em = L.emblem(0)
    bl, br = em["bean"]
    span = 2 * L.R + L.STEP
    x0 = L.CX0 - span / 2
    dots = "".join(f'<circle cx="{L.f(x)}" cy="{L.f(y)}" r="{L.f(L.R)}"/>' for x, y in em["dots"])
    return f'<path d="{bl}"/><path d="{br}"/>{dots}', f"{L.f(x0)} 0 {L.f(span)} {L.f(span)}"


EMBLEM, EMBLEM_VB = emblem_symbol_paths()


def emblem_svg(cls="", extra=""):
    return f'<svg viewBox="{EMBLEM_VB}" aria-hidden="true" class="{cls}" {extra}>{EMBLEM}</svg>'


def pattern():
    """Packaging pattern: 2x2 dot groups, one bean dot per group at varying angles."""
    r, step = 100, 234
    defs = []
    variants = [(0, 0), (1, 90), (3, 0), (2, 90), (0, 90), (3, 90)]
    for i, (pos, rot) in enumerate(variants):
        em = L.emblem(0)
        cx0 = L.CX0 - L.STEP / 2
        centers = [(cx0, r), (cx0 + L.STEP, r), (cx0, r + L.STEP), (cx0 + L.STEP, r + L.STEP)]
        body = []
        for k, (x, y) in enumerate(centers):
            if k == pos:
                bl, br = L.bean_dot(x, y, r)
                body.append(f'<g transform="rotate({rot} {L.f(x)} {L.f(y)})"><path d="{bl}"/><path d="{br}"/></g>')
            else:
                body.append(f'<circle cx="{L.f(x)}" cy="{L.f(y)}" r="{r}"/>')
        defs.append(f'<symbol id="pt{i}" viewBox="{EMBLEM_VB}">{"".join(body)}</symbol>')
    rows = []
    for row in range(5):
        tiles = "".join(f'<svg><use href="#pt{(row * 2 + c) % len(variants)}"/></svg>' for c in range(9))
        rows.append(f'<div class="row">{tiles}{tiles}</div>')
    return (f'<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>{"".join(defs)}</defs></svg>'
            f'<div class="hero__pattern" aria-hidden="true">{"".join(rows)}</div>')


ICON = {
    "menu": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 6h16M4 12h16M4 18h10"/></svg>',
    "pin": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>',
    "ig": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4.2"/><circle cx="17.4" cy="6.6" r="1" fill="currentColor" stroke="none"/></svg>',
    "copy": '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V6a2 2 0 0 1 2-2h9"/></svg>',
    "dl": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 4v11m-5-5 5 5 5-5M5 20h14"/></svg>',
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M4 11 12 4l8 7v9H4z"/></svg>',
}

CHEESECAKE = ('<svg class="art" viewBox="0 0 160 160" aria-hidden="true">'
              '<path d="M18 104 132 58l10 26v34L28 150z" fill="#F6E7C1"/>'
              '<path d="M18 104 132 58l10 26L28 130z" fill="#FBF1D6"/>'
              '<path d="M18 104 132 58c4 2 8 10 10 26L28 130c-6-8-10-18-10-26z" fill="none"/>'
              '<path d="M14 100c40-18 80-34 120-46 6 2 10 10 10 18-40 12-80 28-116 46-8-2-14-10-14-18z" fill="#5B2E12"/>'
              '<path d="M30 102c30-12 60-24 92-34" stroke="#8A4A1F" stroke-width="6" stroke-linecap="round" fill="none" opacity=".6"/>'
              '<path d="M28 130v20l114-32v-34z" fill="#EAD3A0"/></svg>')


# ------------------------------------------------------------------ menu
def price_fa(p):
    return f"{p:,}".translate(FA_DIGITS).replace(",", "٬") + " تومان"


def img_size(name):
    from PIL import Image
    with Image.open(A / "img" / "menu" / f"{name}.webp") as im:
        return im.size


def menu_html(data, img_prefix, cat_tag="h3", item_tag="h4"):
    tabs = "".join(f'<button class="tab" role="tab" data-target="cat-{c["id"]}" aria-selected="{"true" if i == 0 else "false"}">'
                   f'{esc(c["fa"])}<span>{str(len([x for x in c["items"] if x.get("available", True)])).translate(FA_DIGITS)}</span></button>'
                   for i, c in enumerate(data["categories"]))
    cats = []
    for c in data["categories"]:
        items = []
        for it in c["items"]:
            if not it.get("available", True):
                continue
            desc = f'<p class="item__desc">{esc(it["desc"])}</p>' if it.get("desc") else ""
            price = f'<div class="item__price">{price_fa(it["price"])}</div>' if it.get("price") else ""
            items.append(
                f'<article class="item rv"><div class="item__ph"><img src="{img_prefix}{it["img"]}.webp" alt="{esc(it["fa"])} ({esc(it["en"])}) در کافه فوردات" '
                f'loading="lazy" decoding="async" width="{img_size(it["img"])[0]}" height="{img_size(it["img"])[1]}"></div><div class="item__body">'
                f'<{item_tag} class="item__name">{esc(it["fa"])}</{item_tag}><span class="item__en">{esc(it["en"])}</span>{desc}{price}</div></article>')
        cats.append(f'<div class="menu-cat" id="cat-{c["id"]}"><{cat_tag} class="menu-cat__title">{esc(c["fa"])} <small>{esc(c["en"])}</small></{cat_tag}>'
                    f'<div class="menu-grid">{"".join(items)}</div></div>')
    return f'<div class="tabs" role="tablist" aria-label="دسته‌های منو">{tabs}</div>{"".join(cats)}'


# ------------------------------------------------------------------ head
def head(title, desc, path, prefix, extra="", ld_extra=()):
    url = SITE + path
    ld = {
        "@context": "https://schema.org", "@type": "CafeOrCoffeeShop",
        "name": "Four Dots Café Bakery", "alternateName": ["فوردات", "fourdots", "For dots"],
        "url": SITE, "image": SITE + "assets/og.png", "logo": SITE + "assets/icon-512.png",
        "servesCuisine": ["Coffee", "Bakery"], "hasMenu": SITE + "menu/",
        "sameAs": [CAFE["instagram"]],
        "address": {"@type": "PostalAddress", "streetAddress": "علامه طباطبایی جنوبی، نبش خیابان ۳۸ شرقی",
                    "addressLocality": "سعادت‌آباد، تهران", "addressRegion": "تهران", "addressCountry": "IR"},
        "geo": {"@type": "GeoCoordinates", "latitude": LAT, "longitude": LON},
        "hasMap": MAPS[2][4],
        "description": "کافه بیکری در سعادت‌آباد تهران؛ قهوه تخصصی، نان و شیرینی تازه، شیک، اسموتی و فوکاچیا.",
        "photo": [SITE + f"assets/img/menu/{n}.webp" for n in ("latte", "pistachio-croissant", "iced-matcha", "smoked-beef-focaccia")],
    }
    ld["@id"] = SITE + "#cafe"
    graph = [{"@type": "WebSite", "@id": SITE + "#website", "url": SITE, "name": "فوردات | Four Dots Café Bakery",
              "inLanguage": "fa-IR", "publisher": {"@id": SITE + "#cafe"}},
             {k: v for k, v in ld.items() if k != "@context"}, *ld_extra]
    ld = {"@context": "https://schema.org", "@graph": graph}
    return f"""<!doctype html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{url}">
<meta name="theme-color" content="#123F35">
<meta property="og:type" content="website">
<meta property="og:locale" content="fa_IR">
<meta property="og:site_name" content="Four Dots Café Bakery">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}assets/og.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta property="og:image:alt" content="لوگوی فوردات کافه بیکری">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SITE}assets/og.png">
<meta name="geo.region" content="IR-23"><meta name="geo.placename" content="سعادت‌آباد، تهران">
<meta name="geo.position" content="{LAT};{LON}"><meta name="ICBM" content="{LAT}, {LON}">
{VERIFY}
<link rel="icon" href="{prefix}assets/favicon.svg" type="image/svg+xml">
<link rel="icon" href="{prefix}assets/favicon-32.png" sizes="32x32" type="image/png">
<link rel="apple-touch-icon" href="{prefix}assets/apple-touch-icon.png">
<link rel="manifest" href="{prefix}site.webmanifest">
<link rel="preload" href="{prefix}assets/fonts/Vazirmatn-var.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{prefix}assets/style.css?v={VERSION}">
<script>document.documentElement.classList.add("js")</script>
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
{extra}</head>
"""


def nav(prefix, menu_href):
    return (f'<header class="nav"><div class="wrap nav__in">'
            f'<a class="nav__brand" href="{prefix}" aria-label="فوردات، صفحه اصلی">{emblem_svg()}<span>فوردات</span></a>'
            f'<nav class="nav__links" aria-label="اصلی"><a href="#story">داستان ما</a><a href="#favs">ویترین</a>'
            f'<a href="#visit">آدرس</a><a class="btn-pill" href="{menu_href}">منو</a></nav></div></header>')


def footer(prefix):
    logo = inline_logo("cream-accent", cls="foot__logo", label="فوردات")
    return f"""<footer class="foot"><div class="wrap">
<div class="foot__top">{logo}
<a class="foot__ig" href="{CAFE['instagram']}" target="_blank" rel="noopener">{ICON['ig']}<span class="latin">@{CAFE['ig_handle']}</span></a></div>
<div class="foot__bot"><span>{esc(CAFE['address_fa'])}</span><span>© ۱۴۰۵ فوردات کافه بیکری</span></div>
</div></footer>
<script src="{prefix}assets/app.js?v={VERSION}" defer></script>
</body></html>
"""


# ------------------------------------------------------------------ pages
def index_page(menu):
    map_svg = (SRC / "partials" / "map.svg").read_text(encoding="utf8")
    go = "".join(f'<a href="{u}" target="_blank" rel="noopener"><i style="background:{c}">{g}</i><span>{fa}<small class="latin">{en}</small></span></a>'
                 for fa, en, c, g, u in MAPS)
    marquee_items = ["قهوه تخصصی", "<span class=\"en\">Our story, told in dots</span>", "نان و شیرینی تازه", "چیزکیک سن‌سباستین",
                     "سعادت‌آباد", "اسموتی‌های رنگی", "کروسان پسته", "<span class=\"en\">Café · Bakery</span>"]
    mq = "".join(f"<span>{m}</span>" for m in marquee_items)
    story_wordmark = inline_logo("forest", parts=("wordmark",), label="For dots")
    title = "فوردات | کافه بیکری در سعادت‌آباد — Four Dots Café Bakery"
    desc = "فوردات، کافه بیکری در سعادت‌آباد تهران: قهوه تخصصی، نان و شیرینی تازه، شیک و اسموتی. منو، آدرس و مسیریابی."
    return head(title, desc, "", "", ld_extra=[faq_ld()]) + f"""<body>
<a class="sr-only" href="#menu">رفتن به منو</a>
{nav("./", "#menu")}
<main>
<section class="hero" id="top">
{pattern()}<div class="hero__veil"></div>
<div class="wrap hero__in">
{inline_logo("forest", cls="hero__logo")}
<p class="hero__story latin">Our story, told in dots</p>
<h1 class="hero__tag"><span class="sr-only">فوردات، کافه بیکری در سعادت‌آباد تهران: </span>قهوه تخصصی <i></i> نان و شیرینی تازه <i></i> سعادت‌آباد</h1>
<div class="hero__cta"><a class="btn btn--solid" href="#menu">{ICON['menu']}دیدن منو</a><a class="btn btn--ghost" href="#visit">{ICON['pin']}مسیریابی</a></div>
</div>
<a class="hero__scroll" href="#story" aria-label="ادامه"><span></span></a>
</section>

<div class="marquee" aria-hidden="true"><div class="marquee__track">{mq}{mq}{mq}{mq}</div></div>

<section class="sec story" id="story"><div class="wrap story__grid">
<div>
<p class="eyebrow rv">داستان ما</p>
<h2 class="h2 rv">داستان‌مان را<br>با <em>چهار نقطه</em> می‌گوییم</h2>
<p class="lead rv">یک کافه‌بیکری کوچک در سعادت‌آباد تهران، خیابان علامه طباطبایی جنوبی. قهوه را تخصصی دم می‌کنیم، نان و شیرینی هر روز تازه از تنور درمی‌آید، و آخرهفته‌ها جای تو و سفارش همیشگی‌ات خالی نمی‌ماند.</p>
<div class="story__name rv">{story_wordmark}<p>اسم ما یک غلط‌گیری است: <span class="latin">For dots</span>، با یک <b>u</b> که بعداً جا خورد و یک <b>s</b> که خط خورد. یعنی <span class="latin">Four Dots</span>، همان چهار نقطه.</p></div>
</div>
<div class="story__dots">
<div class="dot-card rv" style="--d:.0s"><div><b>قهوه تخصصی</b><small class="latin">SPECIALTY COFFEE</small></div></div>
<div class="dot-card rv" style="--d:.1s"><div><b>نان تازه</b><small class="latin">FRESH BREAD</small></div></div>
<div class="dot-card rv" style="--d:.2s"><div><b>شیرینی</b><small class="latin">PASTRY</small></div></div>
<div class="dot-card rv" style="--d:.3s"><div><b>سفارش همیشگیِ تو</b><small class="latin">YOUR USUAL</small></div></div>
</div>
</div></section>

<section class="sec fav" id="favs"><div class="wrap">
<div class="fav__head"><div><p class="eyebrow rv">از ویترین فوردات</p>
<h2 class="h2 rv">چیزهایی که<br><em>برایشان برمی‌گردید</em></h2></div>
<p class="lead rv">چند انتخاب از روزهای اخیر فوردات، همان‌هایی که در اینستاگرام‌مان دیده‌اید.</p></div>
<div class="fav__grid">
<article class="fav-card fav-card--cheese rv" style="--d:0s;color:#3A2210">{CHEESECAKE}<span class="tag">SAN SEBASTIÁN</span><h3>چیزکیک سن‌سباستین</h3><p>فقط یه برش کافیه… رویه‌ی کاراملی و مغز کرمی.</p></article>
<article class="fav-card fav-card--smoothie rv" style="--d:.08s"><div class="swatches"><i style="background:#F2A93B"></i><i style="background:#D9344A"></i><i style="background:#8E4FA0"></i></div><span class="tag">SMOOTHIES</span><h3>اسموتی‌های رنگی</h3><p>سه طعم، سه انتخاب: انبه، توت‌فرنگی و پشن‌فروت.</p></article>
<article class="fav-card fav-card--tea rv" style="--d:.16s"><div class="swatches"><i style="background:#C2324B"></i><i style="background:#E5B54A"></i><i style="background:#8DB255"></i></div><span class="tag">INFUSIONS</span><h3>دمنوش‌ها</h3><p>کویین بری، گلدن وانیلا و ماچا. پشت این چراغ به کدام رنگ می‌رسی؟</p></article>
<article class="fav-card fav-card--img fav-card--croissant rv" style="--d:.24s"><img src="assets/img/menu/pistachio-croissant.webp" alt="کروسان پسته" loading="lazy" width="480" height="480"><span class="tag">CROISSANT</span><h3>کروسان پسته</h3><p>کروسان با کرم و خلال پسته، کنار یک فنجان لاته.</p></article>
</div></div></section>

<section class="sec menu-sec" id="menu"><div class="wrap">
<div class="menu__head"><p class="eyebrow rv">منو</p><h2 class="h2 rv">منوی <em>فوردات</em></h2>
<p class="lead rv">نوشیدنی گرم و سرد، شیک، فوکاچیا و کروسان.</p></div>
{menu_html(menu, "assets/img/menu/")}
</div></section>

<section class="sec visit" id="visit"><div class="wrap visit__grid">
<div>
<p class="eyebrow rv">سر بزنید</p>
<h2 class="h2 rv">فوردات <em>کجاست؟</em></h2>
<p class="addr rv">{esc(CAFE['address_fa'])}</p>
<p class="addr-sub rv">برای مسیریابی، اپ دلخواهتان را انتخاب کنید.</p>
<div class="go rv">{go}</div>
<button class="copy rv" data-copy="{esc(CAFE['address_fa'])}">{ICON['copy']}<span>کپی آدرس</span></button>
</div>
<div class="map rv" style="--d:.1s">
{map_svg}
<span class="map__label" style="top:20%;right:calc(50% + 14px)">علامه طباطبایی جنوبی</span>
<span class="map__label" style="top:calc(50% - 46px);left:calc(50% + 60px)">۳۸ شرقی</span>
<div class="map__pin">{emblem_svg().replace('<svg ', '<b><svg ', 1)}</b></div>
<a class="map__card" href="{MAPS[0][4]}" target="_blank" rel="noopener">{ICON['pin'].replace('<svg ', '<svg width="18" height="18" ', 1)}فوردات</a>
<span class="map__attr">© <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors</span>
</div>
</div></section>

{faq_html()}
<section class="sec qr" id="qr"><div class="wrap qr__grid">
<div><p class="eyebrow rv">منوی دیجیتال</p>
<h2 class="h2 rv">منو، <em>همیشه دمِ دست</em></h2>
<p class="lead rv">این کد مستقیم منوی خود فوردات را باز می‌کند. اسکنش کنید، یا نسخه‌ی چاپی‌اش را بردارید.</p>
<div class="qr__dl rv"><a class="btn btn--cream" href="assets/qr/fourdots-menu-qr.svg" download>{ICON['dl']}SVG برای چاپ</a><a class="btn btn--ghost" style="color:var(--cream);border-color:rgba(247,243,234,.35)" href="assets/qr/fourdots-menu-qr.png" download>{ICON['dl']}PNG</a></div></div>
<a class="qr__card rv" href="menu/" aria-label="باز کردن منو"><img src="assets/qr/fourdots-menu-qr.svg" alt="QR منوی فوردات" width="300" height="330" loading="lazy"></a>
</div></section>
</main>
""" + footer("")


FAQ = [
    ("فوردات کجاست؟", f"{CAFE['address_fa']}، نزدیک بلوار فرهنگ. برای مسیریابی می‌توانید از نشان، بلد، گوگل مپ یا ویز استفاده کنید."),
    ("در فوردات چه چیزهایی سرو می‌شود؟", "قهوه تخصصی (لاته، آمریکانو و نوشیدنی‌های سرد بر پایه‌ی اسپرسو)، ماچا، نُه طعم شیک، اسموتی، دمنوش، فوکاچیا، کروسان پسته، چیزکیک سن‌سباستین و نان و شیرینی تازه."),
    ("منوی فوردات را کجا ببینم؟", "منوی کامل با عکس همه‌ی آیتم‌ها در صفحه‌ی منوی همین سایت است. QR روی لیوان‌ها و بسته‌ها هم همین منو را باز می‌کند."),
    ("اسم فوردات یعنی چه؟", "فوردات همان Four Dots است، یعنی چهار نقطه‌ی لوگو. روی تابلو For dots نوشته شده؛ یک u بعداً اضافه شده و s خط خورده."),
    ("چطور با فوردات در ارتباط باشم؟", "از طریق دایرکت اینستاگرام فوردات به نشانی fourdots_bakery@."),
]


def faq_html():
    items = "".join(f'<details class="faq__item rv"><summary>{esc(q)}</summary><p>{esc(a)}</p></details>' for q, a in FAQ)
    return (f'<section class="sec faq" id="faq"><div class="wrap faq__wrap"><div><p class="eyebrow rv">سؤال‌های پرتکرار</p>'
            f'<h2 class="h2 rv">درباره‌ی <em>فوردات</em></h2></div><div class="faq__list">{items}</div></div></section>')


def faq_ld():
    return {"@type": "FAQPage", "@id": SITE + "#faq", "inLanguage": "fa-IR",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


def menu_ld(menu):
    secs = []
    for c in menu["categories"]:
        items = []
        for it in c["items"]:
            if not it.get("available", True):
                continue
            mi = {"@type": "MenuItem", "name": it["fa"], "alternateName": it["en"],
                  "image": SITE + f"assets/img/menu/{it['img']}.webp"}
            if it.get("desc"):
                mi["description"] = it["desc"]
            if it.get("price"):  # menu.json prices are toman; schema needs ISO 4217 (rial)
                mi["offers"] = {"@type": "Offer", "price": it["price"] * 10, "priceCurrency": "IRR"}
            items.append(mi)
        secs.append({"@type": "MenuSection", "name": c["fa"], "alternateName": c["en"], "hasMenuItem": items})
    return [{"@type": "Menu", "@id": SITE + "menu/#menu", "name": "منوی فوردات", "url": SITE + "menu/", "inLanguage": "fa-IR",
             "hasMenuSection": secs},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "فوردات", "item": SITE},
                {"@type": "ListItem", "position": 2, "name": "منو", "item": SITE + "menu/"}]}]


def write_sitemap(menu):
    import datetime
    today = datetime.date.today().isoformat()
    imgs = "".join(f"<image:image><image:loc>{SITE}assets/img/menu/{it['img']}.webp</image:loc></image:image>"
                   for c in menu["categories"] for it in c["items"] if it.get("available", True))
    (DOCS / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
        'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">'
        f"<url><loc>{SITE}</loc><lastmod>{today}</lastmod><image:image><image:loc>{SITE}assets/og.png</image:loc></image:image></url>"
        f"<url><loc>{SITE}menu/</loc><lastmod>{today}</lastmod>{imgs}</url></urlset>\n", encoding="utf8")


def menu_page(menu):
    title = "منوی فوردات | Four Dots Café Bakery Menu"
    desc = "منوی کامل فوردات: نوشیدنی گرم و سرد، شیک، فوکاچیا و کروسان."
    logo = inline_logo("forest", label="فوردات کافه بیکری")
    links = (f'<div class="hero__cta" style="opacity:1;transform:none"><a class="btn btn--solid" href="../#visit">{ICON["pin"]}مسیریابی</a>'
             f'<a class="btn btn--ghost" href="{CAFE["instagram"]}" target="_blank" rel="noopener">{ICON["ig"]}اینستاگرام</a>'
             f'<a class="btn btn--ghost" href="../">{ICON["home"]}صفحه اصلی</a></div>')
    return head(title, desc, "menu/", "../", ld_extra=menu_ld(menu)) + f"""<body class="menu-page">
<main>
<div class="wrap mp-top"><a href="../" aria-label="صفحه اصلی فوردات">{logo}</a><h1 class="mp-h1">منوی کافه بیکری فوردات</h1><p>{esc(CAFE['address_short'])}</p></div>
<section class="menu-sec" id="menu"><div class="wrap">
{menu_html(menu, "../assets/img/menu/", "h2", "h3").replace('top:72px', 'top:0')}
</div></section>
<div class="wrap mp-foot">{links}</div>
</main>
""" + footer("../")


def not_found():
    return head("صفحه پیدا نشد | فوردات", "این صفحه وجود ندارد.", "404.html", SITE) + f"""<body>
<main class="hero" style="min-height:100svh"><div class="wrap hero__in" style="gap:22px">
{emblem_svg(extra='style="width:120px;fill:var(--forest)"')}
<h1 class="h2" style="margin:0">این نقطه <em>جا افتاده</em></h1>
<p class="lead" style="text-align:center">صفحه‌ای که دنبالش بودید اینجا نیست.</p>
<div class="hero__cta" style="opacity:1;transform:none"><a class="btn btn--solid" href="{SITE}menu/">{ICON['menu']}منو</a><a class="btn btn--ghost" href="{SITE}">{ICON['home']}صفحه اصلی</a></div>
</div></main></body></html>
"""


# ------------------------------------------------------------------ raster assets
def shot(html_src, out, w, h):
    with tempfile.TemporaryDirectory() as td:
        p = pathlib.Path(td) / "p.html"
        p.write_text(html_src, encoding="utf8")
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--hide-scrollbars",
                        "--force-device-scale-factor=1", f"--window-size={w},{h}", f"--screenshot={out}",
                        "--default-background-color=00000000", p.as_uri()], check=True, capture_output=True, timeout=90)


def icons_and_og():
    fav = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{EMBLEM_VB}"><style>g{{fill:#123F35}}'
           f'@media (prefers-color-scheme:dark){{g{{fill:#C8D9C3}}}}</style><g>{EMBLEM}</g></svg>')
    (A / "favicon.svg").write_text(fav, encoding="utf8")
    tile = lambda size, pad: (f'<!doctype html><style>html,body{{margin:0}}div{{width:{size}px;height:{size}px;background:#123F35;display:grid;place-items:center}}'
                              f'svg{{width:{size - 2 * pad}px;fill:#F7F3EA}}</style><div><svg viewBox="{EMBLEM_VB}">{EMBLEM}</svg></div>')
    shot(tile(180, 40), A / "apple-touch-icon.png", 180, 180)
    shot(tile(512, 130), A / "icon-512.png", 512, 512)
    shot(tile(192, 48), A / "icon-192.png", 192, 192)
    shot(f'<!doctype html><style>html,body{{margin:0}}svg{{width:32px;height:32px;fill:#123F35}}</style><svg viewBox="{EMBLEM_VB}">{EMBLEM}</svg>',
         A / "favicon-32.png", 32, 32)
    font = (A / "fonts" / "Vazirmatn-var.woff2").as_uri()
    logo = L.build("cream-accent")
    og = f"""<!doctype html><style>@font-face{{font-family:V;src:url({font})}}html,body{{margin:0}}
body{{width:1200px;height:630px;background:#123F35;display:flex;align-items:center;justify-content:space-between;padding:0 110px;box-sizing:border-box;font-family:V;color:#F7F3EA;direction:rtl;overflow:hidden;position:relative}}
.l svg{{height:430px;width:auto}}h1{{font-size:92px;margin:0;font-weight:900;line-height:1.1}}p{{font-size:34px;margin:18px 0 0;opacity:.8}}
.dots{{position:absolute;left:-60px;bottom:-60px;width:260px;opacity:.12;fill:#C8D9C3}}</style>
<div><h1>فوردات</h1><p>کافه بیکری · سعادت‌آباد</p><p style="font-size:26px;opacity:.6;direction:ltr;text-align:right">Our story, told in dots</p></div>
<div class="l">{logo}</div>"""
    shot(og, A / "og.png", 1200, 630)
    manifest = {"name": "Four Dots Café Bakery — فوردات", "short_name": "فوردات", "start_url": "./menu/", "scope": "./",
                "display": "standalone", "background_color": "#F7F3EA", "theme_color": "#123F35", "lang": "fa", "dir": "rtl",
                "icons": [{"src": "assets/icon-192.png", "sizes": "192x192", "type": "image/png"},
                          {"src": "assets/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}]}
    (DOCS / "site.webmanifest").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf8")


VERSION = "1"
INDEXNOW_KEY = "f0d7a3c2b9e84d51a6c3e2f1d0b9a8c7"
# Search Console / Bing verification: paste the <meta> tags they give you here, then rebuild.
VERIFY = ""


def main():
    global VERSION
    import hashlib
    css = (SRC / "style.css").read_text(encoding="utf8").replace("../assets/fonts/", "fonts/")
    js = (SRC / "app.js").read_text(encoding="utf8")
    VERSION = hashlib.sha1((css + js).encode()).hexdigest()[:8]
    A.mkdir(parents=True, exist_ok=True)
    (A / "style.css").write_text(css, encoding="utf8")
    (A / "app.js").write_text(js, encoding="utf8")
    menu = json.loads((SRC / "menu.json").read_text(encoding="utf8"))

    (DOCS / "menu").mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(index_page(menu), encoding="utf8")
    (DOCS / "menu" / "index.html").write_text(menu_page(menu), encoding="utf8")
    (DOCS / "404.html").write_text(not_found(), encoding="utf8")
    # QR for the site + full brand kit download
    q = A / "qr"; q.mkdir(exist_ok=True)
    shutil.copy(BRAND / "qr" / "fourdots-qr-forest.svg", q / "fourdots-menu-qr.svg")
    shutil.copy(BRAND / "qr" / "fourdots-qr-forest.png", q / "fourdots-menu-qr.png")
    (DOCS / ".nojekyll").write_text("", encoding="utf8")
    (DOCS / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE}sitemap.xml\n", encoding="utf8")
    write_sitemap(menu)
    (DOCS / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf8")
    if "--no-raster" not in sys.argv:
        icons_and_og()
    print("ok", VERSION, SITE)


if __name__ == "__main__":
    main()
