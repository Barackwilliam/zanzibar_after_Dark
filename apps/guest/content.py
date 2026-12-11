"""Kujenga maudhui ya ukurasa wa mgeni na link za WhatsApp."""

from functools import lru_cache
from urllib.parse import quote

from django.conf import settings
from django.contrib.staticfiles import finders
from django.db.models import Prefetch

from apps.catalog.models import Category, Experience, Price
from apps.core.models import SiteSettings, Theme

DIRECT_TOKEN = "direct"  # ukurasa bila hoteli (mfano link ikishirikiwa). Haigongani na qr_token.
DIRECT_REF = "WEB"


def active_categories():
    experiences = Experience.objects.filter(is_active=True).prefetch_related(
        Prefetch("prices", queryset=Price.objects.select_related("level"), to_attr="price_list"))
    return Category.objects.filter(is_active=True).prefetch_related(
        Prefetch("experiences", queryset=experiences, to_attr="active_experiences")
    )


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


def booking_details(params, experience) -> list[str]:
    """Mistari ya ziada ya ujumbe wa WhatsApp kutoka fomu ya booking (ngazi, watu, tarehe). Inachuja kila kitu."""
    lines = []
    level_id = params.get("level", "")
    if level_id.isdigit() and experience is not None:
        level = next((p.level for p in experience.prices.select_related("level") if p.level_id == int(level_id)), None)
        if level:
            lines.append(f"Level: {level.name}")
    people = params.get("people", "")
    if people.isdigit() and 1 <= int(people) <= 50:
        lines.append(f"People: {int(people)}")
    date = params.get("date", "").strip()
    if date:
        from datetime import date as _date

        try:
            lines.append(f"Start date: {_date.fromisoformat(date[:10]):%d %b %Y}")
        except ValueError:
            pass
    return lines


def theme_for(hotel, site: SiteSettings) -> Theme:
    theme = (hotel.theme if hotel else None) or site.default_theme
    return theme or Theme(name="Default")


def whatsapp_url(site: SiteSettings, label: str | None, hotel, details: list[str] | None = None) -> str:
    lines = [f"Hello {site.brand_name}!"]
    lines.append(f"I'd like to book: {label}." if label else "I'd like some help planning my trip.")
    lines.extend(details or [])
    if hotel:
        lines.append(f"I'm staying at: {hotel.name}.")
    lines.append(f"Ref: {hotel.ref_code if hotel else DIRECT_REF}")
    return f"https://wa.me/{site.whatsapp_number}?text={quote(chr(10).join(lines))}"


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
