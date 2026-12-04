"""
QR codes za hoteli: SVG (kwa printer/designer), PNG yenye logo, na kadi ya kuchapisha (A6, 300dpi).

QR inatumia error correction "H" (30%), ili logo katikati isizuie kuscan. Rangi ni nyeusi
(navy) juu ya nyeupe kwa sababu kila kamera ya simu inasoma mpangilio huo kwa uhakika.
"""

from functools import lru_cache
from io import BytesIO

import segno
from django.conf import settings
from django.contrib.staticfiles import finders
from PIL import Image, ImageDraw, ImageFilter, ImageFont

NAVY = "#060C1D"
CYAN = (28, 200, 240)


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


def _font(size: int, weight: int = 500) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(finders.find("fonts/outfit-latin.woff2"), size)
    try:
        font.set_variation_by_axes([weight])
    except OSError:
        pass
    return font


def qr_image(hotel, size: int = 1200, with_logo: bool = True) -> Image.Image:
    qr = _qr(hotel_url(hotel))
    buffer = BytesIO()
    modules = qr.symbol_size(scale=1, border=4)[0]
    qr.save(buffer, kind="png", scale=max(1, size // modules), border=4, dark=NAVY, light="#FFFFFF")
    image = Image.open(BytesIO(buffer.getvalue())).convert("RGBA").resize((size, size), Image.Resampling.NEAREST)

    logo = _logo()
    if with_logo and logo:
        # Logo ~20% ya upana: ndani ya uwezo wa error correction H.
        logo_size = int(size * 0.2)
        pad = int(logo_size * 0.12)
        badge = Image.new("RGBA", (logo_size + pad * 2,) * 2, (0, 0, 0, 0))
        ImageDraw.Draw(badge).ellipse((0, 0, badge.width - 1, badge.height - 1), fill="#FFFFFF")
        badge.alpha_composite(logo.resize((logo_size, logo_size), Image.Resampling.LANCZOS), (pad, pad))
        offset = ((size - badge.width) // 2,) * 2
        image.alpha_composite(badge, offset)
    return image


def qr_png(hotel, size: int = 1200) -> bytes:
    buffer = BytesIO()
    qr_image(hotel, size).convert("RGB").save(buffer, "PNG", optimize=True)
    return buffer.getvalue()


def _centered(draw, y, text, font, fill, width):
    box = draw.textbbox((0, 0), text, font=font)
    draw.text(((width - (box[2] - box[0])) / 2 - box[0], y), text, font=font, fill=fill)
    return y + (box[3] - box[1])


def _fit(draw, text, max_width, size, weight):
    while size > 20:
        font = _font(size, weight)
        if draw.textlength(text, font=font) <= max_width:
            return font
        size -= 4
    return _font(size, weight)


def table_card(hotel, site) -> Image.Image:
    """Kadi ya A6 (105x148mm @300dpi) ya kuweka chumbani/mezani."""
    w, h = 1240, 1748
    card = Image.new("RGB", (w, h), NAVY)

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-300, -380, w + 300, 520), fill=CYAN + (70,))
    gd.ellipse((-200, h - 380, w + 200, h + 420), fill=(59, 130, 246, 55))
    card.paste(glow.filter(ImageFilter.GaussianBlur(160)), (0, 0), glow.filter(ImageFilter.GaussianBlur(160)))

    draw = ImageDraw.Draw(card)
    draw.rounded_rectangle((36, 36, w - 36, h - 36), radius=56, outline=CYAN + (255,), width=4)

    logo = _logo()
    y = 110
    if logo:
        size = 230
        card.paste(logo.resize((size, size), Image.Resampling.LANCZOS), ((w - size) // 2, y), logo.resize((size, size)))
        y += size + 40

    y = _centered(draw, y, site.brand_name.upper(), _font(46, 600), "#EAF6FB", w) + 34
    y = _centered(draw, y, "Tours · Safari · Transfers · More", _font(40, 400), "#93A9C2", w) + 60

    panel = 760
    qr = qr_image(hotel, size=panel - 80).convert("RGB")
    px = (w - panel) // 2
    draw.rounded_rectangle((px, y, px + panel, y + panel), radius=48, fill="#FFFFFF")
    card.paste(qr, (px + 40, y + 40))
    y += panel + 60

    y = _centered(draw, y, "Scan to explore & book", _fit(draw, "Scan to explore & book", w - 200, 64, 600), CYAN, w) + 26
    y = _centered(draw, y, "Book instantly on WhatsApp", _font(40, 400), "#EAF6FB", w) + 50
    _centered(draw, h - 130, f"{hotel.name}  ·  {hotel.ref_code}", _fit(draw, f"{hotel.name}  ·  {hotel.ref_code}", w - 200, 34, 400), "#93A9C2", w)
    return card


def card_png(hotel, site) -> bytes:
    buffer = BytesIO()
    table_card(hotel, site).save(buffer, "PNG", optimize=True, dpi=(300, 300))
    return buffer.getvalue()


def card_pdf(hotel, site) -> bytes:
    buffer = BytesIO()
    table_card(hotel, site).save(buffer, "PDF", resolution=300.0)
    return buffer.getvalue()
