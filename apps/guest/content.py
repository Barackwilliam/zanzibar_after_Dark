"""Kujenga maudhui ya ukurasa wa mgeni na link za WhatsApp."""

from functools import lru_cache
from urllib.parse import quote

from django.conf import settings
from django.contrib.staticfiles import finders
from django.db.models import Prefetch

from apps.catalog.models import Category, Experience, Price
from apps.catalog.translation import localize
from apps.core.models import SiteSettings, Theme

DIRECT_TOKEN = "direct"  # ukurasa bila hoteli (mfano link ikishirikiwa). Haigongani na qr_token.
DIRECT_REF = "WEB"


def active_categories(lang: str = "en") -> list:
    """Makundi hai + huduma zake + bei, kwa lugha ya mgeni (tafsiri zinawekwa kwa ajili ya kuchora tu)."""
    experiences = Experience.objects.filter(is_active=True).prefetch_related(
        Prefetch("prices", queryset=Price.objects.select_related("level"), to_attr="price_list"))
    categories = list(Category.objects.filter(is_active=True).prefetch_related(
        Prefetch("experiences", queryset=experiences, to_attr="active_experiences")
    ))
    if lang != "en":
        for category in categories:
            localize(category, lang)
            for experience in category.active_experiences:
                localize(experience, lang)
                for price in experience.price_list:
                    localize(price.level, lang)
    return categories


def price_table(experience) -> dict | None:
    """Jedwali la bei la package: safu = idadi ya watu, nguzo = ngazi za malazi. None kama haina bei."""
    prices = getattr(experience, "price_list", None)
    if prices is None:
        prices = list(experience.prices.select_related("level"))
    if not prices:
        return None
    levels = sorted({p.level for p in prices}, key=lambda lv: (lv.sort_order, lv.name))
    by_key = {(p.people, p.level_id): p for p in prices}
    people = sorted({p.people for p in prices})
    lows = [p.low for p in prices if p.low]
    return {
        "levels": levels,
        "people": people,
        "rows": [(n, [by_key.get((n, lv.id)) for lv in levels]) for n in people],
        "has_low": bool(lows),
        "from": min(lows or [p.high for p in prices]),
        "currency": experience.currency,
    }


_FORMAT_CHARS = str.maketrans("", "", "*_~`<>")


def _clean(value: str, limit: int = 60) -> str:
    """Maandishi ya mgeni: mstari mmoja, bila alama za formatting za WhatsApp wala HTML, urefu wa juu."""
    return " ".join(str(value).translate(_FORMAT_CHARS).split())[:limit].strip()


def booking_details(params, experience) -> list[tuple[str, str]]:
    """Mistari ya ziada ya ujumbe wa WhatsApp kutoka fomu ya booking. Kila thamani inachujwa; mbaya zinarukwa."""
    from datetime import date as _date

    lines = []
    name = _clean(params.get("name", ""))
    if name:
        lines.append(("Name", name))
    prices = list(experience.prices.select_related("level")) if experience is not None else []
    level = None
    level_id = params.get("level", "")
    if level_id.isdigit():
        level = next((p.level for p in prices if p.level_id == int(level_id)), None)
        if level:
            lines.append(("Level", level.name))
    people = params.get("people", "")
    people = int(people) if people.isdigit() and 1 <= int(people) <= 50 else None
    if people:
        lines.append(("People", f"{people} {'person' if people == 1 else 'people'}"))
    raw_date = params.get("date", "").strip()
    if raw_date:
        try:
            lines.append(("Start date", f"{_date.fromisoformat(raw_date[:10]):%a %d %b %Y}"))
        except ValueError:
            pass
    if level and people:
        # Bei halisi za jedwali (kwa mtu mmoja) za ngazi na idadi hii; msimu unathibitishwa na timu.
        price = next((p for p in prices if p.level_id == level.id and p.people == people), None)
        if price:
            from .templatetags.guest_tags import money

            text = f"{money(price.high, experience.currency)} high season"
            if price.low:
                text += f" · {money(price.low, experience.currency)} low season"
            lines.append(("Price per person", text))
    room = _clean(params.get("room", ""), 20)
    if room:
        lines.append(("Room", room))
    return lines


def theme_for(hotel, site: SiteSettings) -> Theme:
    theme = (hotel.theme if hotel else None) or site.default_theme
    return theme or Theme(name="Default")


ICONS = {"Name": "👤", "Level": "🏷️", "People": "👥", "Start date": "📅", "Price per person": "💵"}


LINE = "━━━━━━━━━━━━━━━━"


def booking_message(site: SiteSettings, hotel, category, experience, booking: dict, lang: str = "en") -> str:
    """Ujumbe wa kitaalamu wa fomu ya booking: kichwa, safari, bei, mgeni, pickup, maombi, Ref (gawio), lugha."""
    from .booking import booking_lines
    from .templatetags.guest_tags import money

    parts = booking_lines(booking, experience, money)
    item = experience.name if experience is not None else (category.name if category is not None else "Trip planning")
    sub = [category.name] if experience is not None and category is not None else []
    if experience is not None and experience.duration:
        sub.append(experience.duration)
    lines = ["✨ *NEW BOOKING REQUEST* ✨", f"_{site.brand_name}_", LINE, "", f"🌴 *{item}*"]
    if sub:
        lines.append(f"_{' · '.join(sub)}_")
    lines.append("")
    lines += [f"{icon} *{label}:* {value}" for icon, label, value in parts["trip"]]
    if parts["price"]:
        lines.append("")
        lines += [f"{icon} *{label}:* {value}" for icon, label, value in parts["price"]]
    lines += ["", "👤 *GUEST DETAILS*"] + [f"• {label}: {value}" for label, value in parts["guest"]]
    stay = hotel.name if hotel else booking.get("accommodation", "")
    room = booking.get("room", "")
    pickup = []
    if stay or room:
        pickup.append(f"• Hotel: {stay or '-'}{f' · Room {room}' if room else ''}")
    if booking.get("pickup_time"):
        pickup.append(f"• Preferred time: {booking['pickup_time']}")
    if pickup:
        lines += ["", "🚐 *PICKUP*"] + pickup
    if parts["extras"]:
        lines += ["", "📝 *REQUESTS*"] + [f"• {label}: {value}" for label, value in parts["extras"]]
    tail = f"🔖 Ref: {hotel.ref_code if hotel else DIRECT_REF}"
    if lang != "en":
        tail += f" · 🌐 {dict(settings.LANGUAGES).get(lang, lang)}"
    lines += ["", tail, LINE, "Please confirm availability, pickup time and the final price. Thank you! 🙏"]
    return "\n".join(lines)


def whatsapp_message(site: SiteSettings, hotel, category=None, experience=None, details=None, lang: str = "en") -> str:
    """Ujumbe wa booking: salamu, huduma (bold), maelezo ya fomu, hoteli + Ref (gawio), na ombi la kuthibitisha."""
    lines = [f"Hello {site.brand_name} 👋", ""]
    if experience is not None:
        lines += ["I'd like to book:", f"*{experience.name}*", f"_{category.name}_"]
    elif category is not None:
        lines += ["I'm interested in:", f"*{category.name}*"]
    else:
        lines += ["I'd like some help planning my trip in Tanzania & Zanzibar."]
    details = list(details or [])
    room = next((value for label, value in details if label == "Room"), "")
    details = [(label, value) for label, value in details if label != "Room"]
    if details:
        lines += ["", "📋 *My booking details*"]
        lines += [f"{ICONS.get(label, '•')} {label}: {value}" for label, value in details]
    lines.append("")
    if hotel:
        lines.append(f"🏨 Staying at: {hotel.name}{f' · Room {room}' if room else ''}")
    elif room:
        lines.append(f"🚪 Room: {room}")
    lines.append(f"🔖 Ref: {hotel.ref_code if hotel else DIRECT_REF}")
    if lang != "en":  # ujumbe unabaki Kiingereza kwa timu, lakini timu ijue imjibu mgeni kwa lugha gani
        lines.append(f"🌐 Language: {dict(settings.LANGUAGES).get(lang, lang)}")
    lines += ["", "Please confirm availability and the total price. Thank you!"]
    return "\n".join(lines)


def whatsapp_url(site: SiteSettings, hotel, category=None, experience=None, details=None, lang: str = "en",
                 booking: dict | None = None) -> str:
    """api.whatsapp.com moja kwa moja (wa.me inapitisha redirect inayoweza kuharibu emoji na herufi maalum)."""
    phone = "".join(ch for ch in site.whatsapp_number if ch.isdigit())
    message = (booking_message(site, hotel, category, experience, booking, lang) if booking is not None
               else whatsapp_message(site, hotel, category, experience, details, lang))
    text = quote(message, safe="")
    return f"https://api.whatsapp.com/send?phone={phone}&text={text}"


@lru_cache(maxsize=4)
def _read_static(path: str) -> str:
    found = finders.find(path)
    if not found:
        return ""
    with open(found, encoding="utf-8") as fh:
        return fh.read()


def inline_css(path: str) -> str:
    """CSS ndogo ya ukurasa wa mgeni inawekwa ndani ya HTML: hakuna request ya ziada."""
    if settings.DEBUG:
        _read_static.cache_clear()
    return _read_static(path)
