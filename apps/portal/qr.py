"""
QR codes za hoteli: SVG (kwa printer/designer), PNG yenye logo, poster ya ukutani (A4) na kadi ya mezani (A6).

QR inatumia error correction "H" (30%), ili logo katikati isizuie kuscan. Rangi ni nyeusi
(navy) juu ya nyeupe kwa sababu kila kamera ya simu inasoma mpangilio huo kwa uhakika.
Module ni miraba yenye pembe laini na kitovu cha "macho" ni teal: muonekano wa kisasa, usomaji ule ule
(umepimwa kwa ZXing na OpenCV, pamoja na kupunguzwa, kuzungushwa na ukungu).
"""

from functools import lru_cache
from io import BytesIO

import segno
from django.conf import settings
from django.contrib.staticfiles import finders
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


def poster(hotel, site, size=A4) -> Image.Image:
    """Poster ya ukutani: picha ya Zanzibar, kichwa cha kifahari, QR kubwa na hatua 3. A6 ni ile ile kwa ukubwa mdogo."""
    w, h = size
    u = w / 1000  # kipimo: 1u = 1/1000 ya upana
    card = Image.new("RGBA", (w, h), NAVY_RGB + (255,))

    # 1. Picha juu + giza linalofifia hadi navy
    photo_h = round(h * .56)
    hero = _hero(site, hotel)
    if hero:
        card.paste(_cover(hero, w, photo_h), (0, 0))
    else:
        glow = Image.new("RGBA", (w, photo_h), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse((-w * .3, -photo_h * .6, w * 1.3, photo_h * .9), fill=CYAN + (90,))
        card.alpha_composite(glow.filter(ImageFilter.GaussianBlur(120 * u)))
    card.alpha_composite(_gradient(w, photo_h, [(0, 150), (.16, 45), (.3, 120), (.55, 205), (.8, 245), (1, 255)]))

    # Mng'ao laini wa cyan chini (nyuma ya QR)
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((w * .12, 560 * u, w * .88, 1080 * u), fill=CYAN + (55,))
    card.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90 * u)))
    draw = ImageDraw.Draw(card)

    # 2. Upau wa juu: logo + jina la brand | Ref
    margin = 70 * u
    logo = _logo()
    ls = round(92 * u)
    if logo:
        ring = Image.new("RGBA", (ls + 8, ls + 8), (0, 0, 0, 0))
        ImageDraw.Draw(ring).ellipse((0, 0, ls + 7, ls + 7), fill=(255, 255, 255, 60))
        card.alpha_composite(ring, (round(margin) - 4, round(margin) - 4))
        card.alpha_composite(logo.resize((ls, ls), Image.Resampling.LANCZOS), (round(margin), round(margin)))
    _spaced(draw, margin + ls + 26 * u, margin + ls / 2 + 9 * u, site.brand_name.upper(), _font(round(26 * u), 700), INK, 5 * u)
    ref = f"REF {hotel.ref_code}"
    rf = _font(round(22 * u), 700)
    rw = _spaced(ImageDraw.Draw(Image.new("RGB", (1, 1))), 0, 0, ref, rf, INK, 3 * u)
    pill = (w - margin - rw - 56 * u, margin + ls / 2 - 30 * u, w - margin, margin + ls / 2 + 30 * u)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rounded_rectangle(pill, radius=30 * u, fill=(6, 12, 29, 120), outline=(255, 255, 255, 90), width=max(2, round(2 * u)))
    card.alpha_composite(overlay)
    draw = ImageDraw.Draw(card)
    _spaced(draw, pill[0] + 28 * u, margin + ls / 2 + 8 * u, ref, rf, INK, 3 * u)

    # 3. Kichwa: "Discover Zanzibar | & beyond"
    first, _, second = (site.tagline or "Discover Zanzibar | & beyond").partition("|")
    first, second = first.strip(), second.strip()
    y = 300 * u
    kicker = f"WELCOME, GUESTS OF {hotel.name.upper()}"
    kf = _font(round(24 * u), 800)
    while draw.textlength(kicker, font=kf) + 4 * u * len(kicker) > w - 2 * margin and kf.size > 12:
        kf = _font(kf.size - 2, 800)
    _spaced(draw, margin, y, kicker, kf, GOLD, 4 * u)
    hf = _fit(draw, first, w - 2 * margin, round(124 * u), family="serif")
    _text(draw, (margin - 6 * u, y + 30 * u), first, hf, (255, 255, 255), "lt")
    if second:
        sf = _fit(draw, second, w - 2 * margin, round(124 * u), family="serif-italic")
        _text(draw, (margin - 6 * u, y + 30 * u + hf.size * 1.02), second, sf, CYAN, "lt")

    # 4. Kadi nyeupe ya QR (kivuli + pete ya cyan)
    qs = round(360 * u)
    pad = round(30 * u)
    box = qs + pad * 2
    bx, by = (w - box) // 2, round(625 * u)
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((bx - 6 * u, by + 30 * u, bx + box + 6 * u, by + box + 60 * u), radius=60 * u, fill=(0, 0, 0, 170))
    card.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(40 * u)))
    ring = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(ring).rounded_rectangle((bx - 16 * u, by - 16 * u, bx + box + 16 * u, by + box + 16 * u), radius=66 * u,
                                           outline=CYAN + (255,), width=round(10 * u))
    card.alpha_composite(ring.filter(ImageFilter.GaussianBlur(16 * u)))
    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((bx - 9 * u, by - 9 * u, bx + box + 9 * u, by + box + 9 * u), radius=60 * u, outline=CYAN + (255,), width=max(2, round(3 * u)))
    draw.rounded_rectangle((bx, by, bx + box, by + box), radius=52 * u, fill=(255, 255, 255))
    card.alpha_composite(qr_image(hotel, size=qs), (bx + pad, by + pad))
    draw = ImageDraw.Draw(card)

    # "SCAN ME" juu ya kadi
    label = "SCAN TO EXPLORE & BOOK"
    lf = _font(round(22 * u), 800)
    lw = _spaced(ImageDraw.Draw(Image.new("RGB", (1, 1))), 0, 0, label, lf, INK, 3 * u)
    pw, ph = lw + 70 * u, 58 * u
    px, py = (w - pw) / 2, by - ph / 2 - 9 * u
    draw.rounded_rectangle((px, py, px + pw, py + ph), radius=ph / 2, fill=CYAN)
    _spaced(draw, w / 2, py + ph / 2 + 8 * u, label, lf, NAVY_RGB, 3 * u, anchor="m")

    # 5. Hatua 3
    y = by + box + 92 * u
    steps = [("01", "Scan", "the code"), ("02", "Choose", "your experience"), ("03", "Book", "on WhatsApp")]
    col = (w - 2 * margin) / 3
    for i, (num, title, sub) in enumerate(steps):
        cx = margin + col * i + col / 2
        _text(draw, (cx, y), num, _font(round(58 * u), family="serif-italic"), GOLD, "ms")
        _text(draw, (cx, y + 50 * u), title, _font(round(36 * u), 800), (255, 255, 255), "ms")
        _text(draw, (cx, y + 88 * u), sub, _font(round(26 * u), 500), MUTE, "ms")
        if i:
            x = margin + col * i
            draw.line((x, y - 50 * u, x, y + 95 * u), fill=(255, 255, 255, 40), width=max(1, round(2 * u)))
    draw = ImageDraw.Draw(card)

    # 6. Huduma
    from apps.guest.content import active_categories

    names = [c.name.replace("Zanzibar ", "") for c in active_categories()][:8]
    if names:
        y += 138 * u
        lines = [names[:4], names[4:]] if len(names) > 4 else [names]
        sf = _font(round(25 * u), 600)
        for line in lines:
            if not line:
                continue
            text = "   ·   ".join(line)
            sf_line = _fit(draw, text, w - 2 * margin, sf.size, 600)
            _text(draw, (w / 2, y), text, sf_line, (200, 214, 228), "ms")
            y += 40 * u

    # 7. Chini: jina la hoteli | link
    fy = h - 42 * u
    draw.line((margin, fy - 36 * u, w - margin, fy - 36 * u), fill=CYAN + (255,), width=max(1, round(2 * u)))
    _text(draw, (margin, fy), hotel.name, _fit(draw, hotel.name, w * .5, round(28 * u), 700), INK, "ls")
    host = settings.PUBLIC_BASE_URL.split("//")[-1].rstrip("/")
    _text(draw, (w - margin, fy), host, _fit(draw, host, w * .4, round(24 * u), 500), MUTE, "rs")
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
    image = poster(hotel, site)
    if preview:  # preview ya portal: ndogo ili ifunguke haraka
        image = image.resize((A4[0] // 2, A4[1] // 2), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        image.save(buffer, "WEBP", quality=82)
        return buffer.getvalue()
    return _save(image, "png")


def poster_pdf(hotel, site) -> bytes:
    return _save(poster(hotel, site), "pdf")
