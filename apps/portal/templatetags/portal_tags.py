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
