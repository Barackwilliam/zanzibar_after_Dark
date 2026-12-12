"""
QR codes za hoteli: SVG (kwa printer/designer), PNG yenye logo, poster ya ukutani (A4) na kadi ya mezani (A6).

QR inatumia error correction "H" (30%), ili logo katikati isizuie kuscan. Rangi ni nyeusi
(navy) juu ya nyeupe kwa sababu kila kamera ya simu inasoma mpangilio huo kwa uhakika.
Module ni miraba yenye pembe laini na kitovu cha "macho" ni teal: muonekano wa kisasa, usomaji ule ule
(umepimwa kwa ZXing na OpenCV, pamoja na kupunguzwa, kuzungushwa na ukungu).
"""

import hashlib
import logging
from functools import lru_cache
from io import BytesIO

import segno
from django.conf import settings
from django.contrib.staticfiles import finders
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from PIL import Image, ImageDraw, ImageFilter, ImageFont

NAVY = "#060C1D"
NAVY_RGB = (6, 12, 29)
CYAN = (28, 200, 240)
EYE = (10, 92, 122)  # teal iliyokolea: inaonekana tofauti lakini bado ina contrast kubwa kwa kamera
GOLD = (233, 184, 114)
INK = (234, 246, 251)
MUTE = (147, 169, 194)
A4 = (2480, 3508)  # 300dpi
A6 = (1240, 1748)


def hotel_url(hotel) -> str:
    return f"{settings.PUBLIC_BASE_URL.rstrip('/')}/h/{hotel.qr_token}"


def _qr(url: str):
    return segno.make(url, error="h", micro=False)


def qr_svg(hotel) -> bytes:
    buffer = BytesIO()
    _qr(hotel_url(hotel)).save(buffer, kind="svg", scale=10, border=4, dark=NAVY, light="#FFFFFF", xmldecl=True)
    return buffer.getvalue()


@lru_cache(maxsize=1)
def _logo() -> Image.Image | None:
    path = finders.find("brand/logo-512.webp") or finders.find("brand/logo-256.webp")
    return Image.open(path).convert("RGBA") if path else None


@lru_cache(maxsize=32)
def _font(size: int, weight: int = 500, family: str = "jakarta") -> ImageFont.FreeTypeFont:
    files = {"jakarta": "fonts/plus-jakarta-sans-latin.woff2", "serif": "fonts/instrument-serif-latin.woff2",
             "serif-italic": "fonts/instrument-serif-latin-italic.woff2", "outfit": "fonts/outfit-latin.woff2"}
    font = ImageFont.truetype(finders.find(files[family]), size)
    if family in ("jakarta", "outfit"):
        try:
            font.set_variation_by_axes([weight])
        except OSError:
            pass
    return font


def qr_image(hotel, size: int = 1200, with_logo: bool = True) -> Image.Image:
    """QR ya kisasa: module zenye pembe laini, macho yenye kitovu cha teal, logo katikati. Nyuma ni nyeupe, ukingo wa module 4."""
    qr = _qr(hotel_url(hotel))
    matrix = [list(row) for row in qr.matrix]
    n = len(matrix)
    border = 4
    ss = 3  # supersampling ili mviringo uwe laini
    module = size * ss / (n + 2 * border)
    big = Image.new("RGB", (round(size * ss),) * 2, "#FFFFFF")
    draw = ImageDraw.Draw(big)

    def in_eye(r, c):
        return any(r0 <= r < r0 + 7 and c0 <= c < c0 + 7 for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)))

    # Miraba yenye pembe laini (sio nukta ndogo): imepimwa kusomeka kwa ZXing na OpenCV hata ikiwa ndogo.
    for r, row in enumerate(matrix):
        for c, value in enumerate(row):
            if value and not in_eye(r, c):
                x, y = (c + border) * module, (r + border) * module
                draw.rounded_rectangle((x, y, x + module, y + module), radius=module * .32, fill=NAVY)

    for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
        x, y = (c0 + border) * module, (r0 + border) * module
        # Macho ni miraba kamili: pembe za mviringo hapa zilivunja usomaji kwenye OpenCV (0/8).
        draw.rectangle((x, y, x + 7 * module, y + 7 * module), fill=NAVY)
        draw.rectangle((x + module, y + module, x + 6 * module, y + 6 * module), fill="#FFFFFF")
        draw.rectangle((x + 2 * module, y + 2 * module, x + 5 * module, y + 5 * module), fill=EYE)

    image = big.resize((size, size), Image.Resampling.LANCZOS).convert("RGBA")
    logo = _logo()
    if with_logo and logo:
        # Logo ~20% ya upana: ndani ya uwezo wa error correction H.
        logo_size = int(size * 0.2)
        pad = int(logo_size * 0.12)
        badge = Image.new("RGBA", ((logo_size + pad * 2) * 2,) * 2, (0, 0, 0, 0))
        ImageDraw.Draw(badge).ellipse((0, 0, badge.width - 1, badge.height - 1), fill="#FFFFFF")
        badge = badge.resize((logo_size + pad * 2,) * 2, Image.Resampling.LANCZOS)
        badge.alpha_composite(logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS), (pad, pad))
        image.alpha_composite(badge, ((size - badge.width) // 2,) * 2)
    return image


def qr_png(hotel, size: int = 1200) -> bytes:
    buffer = BytesIO()
    qr_image(hotel, size).convert("RGB").save(buffer, "PNG", optimize=True)
    return buffer.getvalue()


# ---------------------------------------------------------------- poster / kadi

def _hero(site, hotel) -> Image.Image | None:
    from apps.guest.content import theme_for

    theme = theme_for(hotel, site)
    if not theme.hero_image:
        return None
    try:
        with theme.hero_image.open("rb") as f:
            return Image.open(BytesIO(f.read())).convert("RGB")
    except Exception:  # picha haipatikani (storage) => poster bila picha, isishindwe
        return None


def _cover(image: Image.Image, w: int, h: int) -> Image.Image:
    scale = max(w / image.width, h / image.height)
    image = image.resize((round(image.width * scale), round(image.height * scale)), Image.Resampling.LANCZOS)
    left, top = (image.width - w) // 2, (image.height - h) // 2
    return image.crop((left, top, left + w, top + h))


def _gradient(w: int, h: int, stops) -> Image.Image:
    """Gradient ya wima ya rangi ya navy: stops = [(nafasi 0..1, alpha 0..255)]."""
    column = Image.new("L", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        for (p0, a0), (p1, a1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                column.putpixel((0, y), round(a0 + (a1 - a0) * (t - p0) / max(p1 - p0, 1e-6)))
                break
    overlay = Image.new("RGBA", (w, h), NAVY_RGB + (0,))
    overlay.putalpha(column.resize((w, h)))
    return overlay


def _text(draw, xy, text, font, fill, anchor="la"):
    draw.text(xy, text, font=font, fill=fill, anchor=anchor)


def _fit(draw, text, max_width, size, weight=500, family="jakarta"):
    while size > 10:
        font = _font(size, weight, family)
        if draw.textlength(text, font=font) <= max_width:
            return font
        size -= 2
    return _font(size, weight, family)


def _spaced(draw, x, y, text, font, fill, spacing, anchor="l"):
    """Maandishi yenye nafasi kati ya herufi (tracking), kwa lebo ndogo za herufi kubwa."""
    width = sum(draw.textlength(ch, font=font) for ch in text) + spacing * (len(text) - 1)
    if anchor == "m":
        x -= width / 2
    elif anchor == "r":
        x -= width
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill, anchor="ls")
        x += draw.textlength(ch, font=font) + spacing
    return width


BLUE_TOP = (6, 44, 140)
BLUE_MID = (16, 96, 214)
BAND = (8, 30, 104)
YELLOW = (255, 205, 46)
WHITE = (255, 255, 255)


def _vgrad(w: int, h: int, color, stops) -> Image.Image:
    """Gradient ya wima ya rangi moja: stops = [(nafasi 0..1, alpha 0..255)]."""
    column = Image.new("L", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        for (p0, a0), (p1, a1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                column.putpixel((0, y), round(a0 + (a1 - a0) * (t - p0) / max(p1 - p0, 1e-6)))
                break
    overlay = Image.new("RGBA", (w, h), tuple(color) + (0,))
    overlay.putalpha(column.resize((w, h)))
    return overlay


def _shadow_text(card, xy, text, font, fill, anchor, blur, alpha=150):
    """Maandishi yenye kivuli laini (yasomeke juu ya picha)."""
    pos = (xy[0], xy[1] + blur * .4)
    box = ImageDraw.Draw(card).textbbox(pos, text, font=font, anchor=anchor)
    _soft(card, box, blur, lambda d, dx, dy: d.text((pos[0] + dx, pos[1] + dy), text, font=font, fill=(3, 18, 70, alpha), anchor=anchor))
    ImageDraw.Draw(card).text(xy, text, font=font, fill=fill, anchor=anchor)


def _soft(card, box, blur, paint):
    """Kivuli/mng'ao laini, lakini blur inafanyika kwenye eneo lake tu (sio poster nzima),
    na blur kubwa inafanyika kwenye nakala ndogo. Ndiyo inayofanya poster itoke haraka."""
    pad = round(blur * 3) + 2
    x0, y0 = max(0, round(box[0]) - pad), max(0, round(box[1]) - pad)
    x1, y1 = min(card.width, round(box[2]) + pad), min(card.height, round(box[3]) + pad)
    if x1 <= x0 or y1 <= y0:
        return
    layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    paint(ImageDraw.Draw(layer), -x0, -y0)
    f = max(1, int(blur // 8))
    if f > 1:
        small = layer.resize((max(1, layer.width // f), max(1, layer.height // f)), Image.BOX)
        layer = small.filter(ImageFilter.GaussianBlur(blur / f)).resize(layer.size, Image.BILINEAR)
    else:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    card.alpha_composite(layer, (x0, y0))


def _icon(draw, kind, cx, cy, r, width):
    """Icons rahisi kwa Pillow (scan, chagua, WhatsApp) ndani ya duara."""
    if kind == "scan":
        a, b = r * .55, r * .22
        for sx in (-1, 1):
            for sy in (-1, 1):
                x, y = cx + sx * a, cy + sy * a
                draw.line((x, y, x - sx * b, y), fill=WHITE, width=width)
                draw.line((x, y, x, y - sy * b), fill=WHITE, width=width)
        draw.line((cx - a * .7, cy, cx + a * .7, cy), fill=WHITE, width=width)
    elif kind == "choose":
        pts = [(cx + r * .55, cy - r * .55), (cx - r * .55, cy - r * .05), (cx - r * .02, cy + r * .02), (cx + r * .05, cy + r * .55)]
        draw.polygon(pts, outline=WHITE, width=width)
    else:  # WhatsApp: kiputo cha mazungumzo + simu
        q = r * .58
        draw.ellipse((cx - q, cy - q, cx + q, cy + q), outline=WHITE, width=width)
        draw.polygon([(cx - q * .78, cy + q * .45), (cx - q * 1.02, cy + q * 1.05), (cx - q * .35, cy + q * .85)], fill=WHITE)
        p = q * .5
        draw.arc((cx - p, cy - p, cx + p, cy + p), 100, 260, fill=WHITE, width=round(width * 1.4))
        draw.ellipse((cx - p * 1.05, cy - p * 1.1, cx - p * .45, cy - p * .5), fill=WHITE)
        draw.ellipse((cx + p * .05, cy + p * .45, cx + p * .65, cy + p * 1.05), fill=WHITE)


def poster(hotel, site, size=A4) -> Image.Image:
    """Poster ya ukutani (A4) / kadi ya meza (A6): bluu angavu ya bahari, logo + jina juu, "Discover Zanzibar & Beyond",
    QR kubwa kwenye kadi nyeupe yenye mpaka wa njano, hatua 3 (Scan, Choose, Book) na upau wa navy chini wenye Ref ya hoteli."""
    w, h = size
    u = w / 1000  # kipimo: 1u = 1/1000 ya upana; A4/A6 = 1414u kwenda chini
    card = Image.new("RGBA", (w, h), BLUE_MID + (255,))

    # 1. Mandhari: picha ya Zanzibar chini, bluu angavu inayofifia juu
    hero = _hero(site, hotel)
    if hero:
        card.paste(_cover(hero, w, h), (0, 0))
        card.alpha_composite(Image.new("RGBA", (w, h), (0, 70, 200, 35)))
    card.alpha_composite(_vgrad(w, h, BLUE_TOP, [(0, 255), (.26, 230), (.42, 110), (.58, 25), (.82, 70), (1, 210)]))
    oval = (w * .05, 380 * u, w * .95, 1150 * u)
    _soft(card, oval, 110 * u, lambda d, dx, dy: d.ellipse((oval[0] + dx, oval[1] + dy, oval[2] + dx, oval[3] + dy), fill=(30, 120, 240, 60)))
    draw = ImageDraw.Draw(card)

    # 2. Logo | ZANZIBAR / AFTER DARK
    words = site.brand_name.upper().split()
    top, bottom = (" ".join(words[:1]), " ".join(words[1:])) if len(words) > 1 else (site.brand_name.upper(), "")
    tf, bf = _font(round(54 * u), 800), _font(round(31 * u), 600)
    tw = max(draw.textlength(top, font=tf) + 4 * u * len(top), draw.textlength(bottom, font=bf) + 9 * u * len(bottom))
    ls = round(108 * u)
    group = ls + 60 * u + tw
    gx, gy = (w - group) / 2, 52 * u
    logo = _logo()
    if logo:
        halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(halo).ellipse((gx - 8 * u, gy - 8 * u, gx + ls + 8 * u, gy + ls + 8 * u), fill=(255, 255, 255, 235))
        card.alpha_composite(halo)
        card.alpha_composite(logo.resize((ls, ls), Image.Resampling.LANCZOS), (round(gx), round(gy)))
    draw = ImageDraw.Draw(card)
    dx = gx + ls + 30 * u
    draw.line((dx, gy + 8 * u, dx, gy + ls - 8 * u), fill=WHITE, width=max(2, round(4 * u)))
    _spaced(draw, dx + 30 * u, gy + ls * .52, top, tf, WHITE, 4 * u)
    if bottom:
        _spaced(draw, dx + 32 * u, gy + ls * .9, bottom, bf, WHITE, 9 * u)

    # 3. WELCOME TO THE SPICE ISLAND (na mistari ya njano)
    y = 222 * u
    kf = _font(round(26 * u), 700)
    kw = _spaced(draw, w / 2, y, "WELCOME TO THE SPICE ISLAND", kf, WHITE, 8 * u, anchor="m")
    lw = max(2, round(4 * u))
    draw.line((60 * u, y - 10 * u, w / 2 - kw / 2 - 30 * u, y - 10 * u), fill=YELLOW, width=lw)
    draw.line((w / 2 + kw / 2 + 30 * u, y - 10 * u, w - 60 * u, y - 10 * u), fill=YELLOW, width=lw)

    # 4. Discover / Zanzibar / & Beyond (kutoka tagline "Discover Zanzibar | & beyond")
    first, _, second = (site.tagline or "Discover Zanzibar | & beyond").partition("|")
    parts = first.strip().split(" ", 1)
    small, big = (parts[0], parts[1]) if len(parts) == 2 else ("", parts[0])
    second = second.strip().title() or ""
    y = 318 * u
    if small:
        _shadow_text(card, (w / 2, y), small, _font(round(66 * u), family="serif"), WHITE, "ms", 12 * u)
        y += 104 * u
    bigf = _fit(draw, big, w - 160 * u, round(124 * u), family="serif")
    _shadow_text(card, (w / 2, y), big, bigf, WHITE, "ms", 18 * u)
    if second:
        y += 82 * u
        _shadow_text(card, (w / 2, y), second, _fit(draw, second, w - 200 * u, round(84 * u), family="serif-italic"), YELLOW, "ms", 14 * u)

    # 5. QR kwenye kadi nyeupe yenye mpaka wa njano
    box = round(560 * u)
    bx, by = round((w - box) / 2), round(548 * u)
    rect = (bx, by + 26 * u, bx + box, by + box + 40 * u)
    _soft(card, rect, 34 * u, lambda d, dx, dy: d.rounded_rectangle((rect[0] + dx, rect[1] + dy, rect[2] + dx, rect[3] + dy), radius=50 * u, fill=(2, 14, 60, 170)))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((bx - 14 * u, by - 14 * u, bx + box + 14 * u, by + box + 14 * u), radius=56 * u, fill=YELLOW)
    draw.rounded_rectangle((bx, by, bx + box, by + box), radius=44 * u, fill=WHITE)
    qs = round(box - 36 * u)
    card.alpha_composite(qr_image(hotel, size=qs), (bx + (box - qs) // 2, by + (box - qs) // 2))
    draw = ImageDraw.Draw(card)

    # 6. Hatua 3: duara la navy lenye pete ya njano + icon, kidonge cha njano, maelezo
    steps = [("scan", "01. SCAN", "Scan the code"), ("choose", "02. CHOOSE", "Choose your experience"), ("whatsapp", "03. BOOK", "Book on WhatsApp")]
    col = (w - 120 * u) / 3
    cy, r = 1184 * u, 40 * u
    pf, sf = _font(round(23 * u), 800), _font(round(21 * u), 600)
    for i, (icon, label, sub) in enumerate(steps):
        cx = 60 * u + col * i + col / 2
        if i:
            x = 60 * u + col * i
            draw.line((x, cy - 40 * u, x, cy + 112 * u), fill=YELLOW, width=max(2, round(4 * u)))
        draw.ellipse((cx - r - 7 * u, cy - r - 7 * u, cx + r + 7 * u, cy + r + 7 * u), fill=YELLOW)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BAND)
        _icon(draw, icon, cx, cy, r, max(2, round(5.5 * u)))
        pw = draw.textlength(label, font=pf) + 44 * u
        py = cy + r + 20 * u
        draw.rounded_rectangle((cx - pw / 2, py, cx + pw / 2, py + 40 * u), radius=20 * u, fill=YELLOW)
        _text(draw, (cx, py + 28 * u), label, pf, BAND, "ms")
        subf = _fit(draw, sub, col - 30 * u, sf.size, 600)
        _shadow_text(card, (cx, py + 72 * u), sub, subf, WHITE, "ms", 8 * u, 200)
        draw = ImageDraw.Draw(card)

    # 7. Upau wa chini: wimbi la njano + navy, ujumbe na Ref ya hoteli
    top_y = 1350 * u
    wave = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    wd = ImageDraw.Draw(wave)
    wd.ellipse((-w * .3, top_y - 10 * u, w * 1.3, top_y + 260 * u), fill=YELLOW + (255,))
    wd.ellipse((-w * .3, top_y + 6 * u, w * 1.3, top_y + 290 * u), fill=BAND + (255,))
    wd.rectangle((0, min(top_y + 50 * u, h - 1), w, h), fill=BAND + (255,))
    card.alpha_composite(wave)
    draw = ImageDraw.Draw(card)
    mf = _font(round(23 * u), 700)
    mw = _spaced(draw, w / 2, h - 38 * u, "EXPERIENCE THE MAGIC OF ZANZIBAR", mf, WHITE, 7 * u, anchor="m")
    draw.line((50 * u, h - 46 * u, w / 2 - mw / 2 - 26 * u, h - 46 * u), fill=YELLOW, width=lw)
    draw.line((w / 2 + mw / 2 + 26 * u, h - 46 * u, w - 50 * u, h - 46 * u), fill=YELLOW, width=lw)
    ref = f"{hotel.name} · Ref {hotel.ref_code}"
    _text(draw, (w / 2, h - 12 * u), ref, _fit(draw, ref, w - 200 * u, round(17 * u), 600), (190, 205, 240), "ms")
    return card.convert("RGB")


def _save(image, kind) -> bytes:
    buffer = BytesIO()
    if kind == "pdf":
        image.save(buffer, "PDF", resolution=300.0)
    else:
        image.save(buffer, "PNG", optimize=True, dpi=(300, 300))
    return buffer.getvalue()


def table_card(hotel, site) -> Image.Image:
    """Kadi ya A6 (105x148mm @300dpi) ya mezani: design ile ile ya poster kwa ukubwa mdogo."""
    return poster(hotel, site, A6)


def card_png(hotel, site) -> bytes:
    return _save(table_card(hotel, site), "png")


def card_pdf(hotel, site) -> bytes:
    return _save(table_card(hotel, site), "pdf")


def poster_png(hotel, site, preview=False) -> bytes:
    if preview:  # preview ya portal: design ile ile kwa ukubwa wa A6 (haraka mara ~8 kuliko A4), kisha ndogo zaidi
        image = poster(hotel, site, A6).resize((A6[0] // 2, A6[1] // 2), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, "WEBP", quality=82)
        return buffer.getvalue()
    return _save(poster(hotel, site), "png")


def poster_pdf(hotel, site) -> bytes:
    return _save(poster(hotel, site), "pdf")


# ---- Kuhifadhi files zilizotengenezwa ----
# Poster ya A4 inachukua sekunde kadhaa kwenye server ndogo (Render free). Kwa hiyo kila file linatengenezwa
# mara moja tu na kuhifadhiwa kwenye storage (Supabase kwenye production). Alama (fingerprint) inabadilika
# yenyewe jina/link ya hoteli, tagline au picha ya theme ikibadilika, na file linatengenezwa upya.
DESIGN_VERSION = 2  # ongeza ukibadilisha design ya poster/QR
CACHE_DIR = "qr-cache"
log = logging.getLogger(__name__)


def fingerprint(hotel, site) -> str:
    from apps.guest.content import theme_for

    theme = theme_for(hotel, site)
    parts = [DESIGN_VERSION, hotel.ref_code, hotel.name, hotel_url(hotel), site.tagline,
             theme.pk, theme.hero_image.name if theme.hero_image else ""]
    return hashlib.sha1("|".join(map(str, parts)).encode()).hexdigest()[:12]


def _cache_name(hotel, kind, ext, fp) -> str:
    return f"{CACHE_DIR}/{hotel.ref_code}-{kind}-{fp}.{ext}"


def is_cached(hotel, site, kind, ext, fp=None) -> bool:
    try:
        return default_storage.exists(_cache_name(hotel, kind, ext, fp or fingerprint(hotel, site)))
    except Exception:
        return False


def cached(hotel, site, kind, ext, make, fp=None) -> bytes:
    """Rudisha file lililohifadhiwa; kama halipo, litengeneze, lihifadhi, na ufute matoleo ya zamani."""
    fp = fp or fingerprint(hotel, site)
    name = _cache_name(hotel, kind, ext, fp)
    try:
        if default_storage.exists(name):
            with default_storage.open(name, "rb") as f:
                return f.read()
    except Exception:  # storage ikisumbua, tengeneza tu (isishindwe)
        log.warning("qr cache read failed: %s", name, exc_info=True)
    data = make()
    try:
        prefix = f"{hotel.ref_code}-{kind}-"
        _dirs, files = default_storage.listdir(CACHE_DIR) if default_storage.exists(CACHE_DIR) else ([], [])
        for old in files:
            if old.startswith(prefix) and old.endswith(f".{ext}"):
                default_storage.delete(f"{CACHE_DIR}/{old}")
        default_storage.save(name, ContentFile(data))
    except Exception:
        log.warning("qr cache write failed: %s", name, exc_info=True)
    return data


# Files zote za hoteli moja: kind -> (ext, content type, jina la file, kitengenezaji)
FILES = {
    "svg": ("svg", "image/svg+xml", "qr.svg", lambda h, s: qr_svg(h)),
    "png": ("png", "image/png", "qr.png", lambda h, s: qr_png(h)),
    "card": ("png", "image/png", "card.png", card_png),
    "pdf": ("pdf", "application/pdf", "card.pdf", card_pdf),
    "poster": ("pdf", "application/pdf", "poster-A4.pdf", poster_pdf),
    "poster-png": ("png", "image/png", "poster-A4.png", poster_png),
    "poster-preview": ("webp", "image/webp", "poster.webp", lambda h, s: poster_png(h, s, preview=True)),
}
# Zinazoingia kwenye ZIP ya hoteli zote
PACK = ("poster", "pdf", "png", "svg")


def get_file(hotel, site, kind, fp=None) -> bytes:
    ext, _type, _name, make = FILES[kind]
    if kind == "svg":  # ndogo na ya haraka: haihitaji kuhifadhiwa
        return make(hotel, site)
    return cached(hotel, site, kind, ext, lambda: make(hotel, site), fp)
