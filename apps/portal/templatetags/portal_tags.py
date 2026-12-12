from django import template

from apps.guest.templatetags.guest_tags import money

register = template.Library()
register.filter("money", money)


@register.filter
def get(mapping, key):
    return (mapping or {}).get(key)


@register.filter
def pct(part, whole):
    return round(part * 100 / whole) if whole else 0


@register.filter
def num(value):
    """1925 -> 1,925 (bila kuongeza django.contrib.humanize)."""
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return value
