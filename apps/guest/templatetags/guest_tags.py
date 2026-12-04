from decimal import Decimal

from django import template
from django.utils.html import format_html

register = template.Library()


@register.filter
def money(value, currency="USD"):
    """$120 au TSh 50,000."""
    if value in (None, ""):
        return ""
    amount = Decimal(value)
    text = f"{amount:,.0f}" if amount == amount.to_integral() else f"{amount:,.2f}"
    return f"${text}" if currency == "USD" else f"TSh {text}"


@register.simple_tag
def headline(text):
    """'Discover Zanzibar | & beyond' -> sehemu ya pili inang'aa."""
    first, _, second = (text or "").partition("|")
    if not second:
        return first
    return format_html('{} <span class="glow-text">{}</span>', first.strip(), second.strip())


@register.filter
def pad2(value):
    return f"{int(value):02d}"
