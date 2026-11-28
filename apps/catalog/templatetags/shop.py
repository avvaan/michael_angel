from decimal import Decimal

from django import template
from django.conf import settings

register = template.Library()

SYMBOLS = {"eur": "€", "usd": "$", "gbp": "£", "chf": "CHF", "pln": "zł", "czk": "Kč"}


@register.filter
def money(value, currency=None):
    """12345.5 -> «12 345,50 €» (or «$12,345.50» for USD)."""
    if value in (None, ""):
        return ""
    value = Decimal(value).quantize(Decimal("0.01"))
    cur = (currency or settings.SHOP_CURRENCY).lower()
    symbol = SYMBOLS.get(cur, cur.upper())
    whole, frac = f"{value:,.2f}".split(".")
    if cur == "usd":
        return f"${whole}.{frac}"
    text = whole.replace(",", " ")
    if frac != "00":
        text += f",{frac}"
    return f"{text} {symbol}"
