from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def money(value, currency=None):
    """US dollars: 119 -> «$119», 1234.5 -> «$1,234.50». `currency` is kept for old call sites."""
    if value in (None, ""):
        return ""
    value = Decimal(value).quantize(Decimal("0.01"))
    sign = "−" if value < 0 else ""
    text = f"{abs(value):,.2f}"
    if text.endswith(".00"):
        text = text[:-3]
    return f"{sign}${text}"
