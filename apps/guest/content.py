"""Kujenga maudhui ya ukurasa wa mgeni na link za WhatsApp."""

from functools import lru_cache
from urllib.parse import quote

from django.conf import settings
from django.contrib.staticfiles import finders
from django.db.models import Prefetch

from apps.catalog.models import Category, Experience
from apps.core.models import SiteSettings, Theme

DIRECT_TOKEN = "direct"  # ukurasa bila hoteli (mfano link ikishirikiwa). Haigongani na qr_token.
DIRECT_REF = "WEB"


def active_categories():
    return Category.objects.filter(is_active=True).prefetch_related(
        Prefetch("experiences", queryset=Experience.objects.filter(is_active=True), to_attr="active_experiences")
    )


def theme_for(hotel, site: SiteSettings) -> Theme:
    theme = (hotel.theme if hotel else None) or site.default_theme
    return theme or Theme(name="Default")


def whatsapp_url(site: SiteSettings, label: str | None, hotel) -> str:
    lines = [f"Hello {site.brand_name}!"]
    lines.append(f"I'd like to book: {label}." if label else "I'd like some help planning my trip.")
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
