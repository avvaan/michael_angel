"""Session-based shopping cart.

The cart lives in the session as {key: {"product": id, "variant": id|None, "qty": n}}.
Prices are always read from the database, never trusted from the session.
"""

from dataclasses import dataclass
from decimal import Decimal

from apps.catalog.models import Product, ProductVariant

SESSION_KEY = "cart"
MAX_QTY = 20


@dataclass
class CartLine:
    key: str
    product: Product
    variant: ProductVariant | None
    quantity: int

    @property
    def unit_price(self) -> Decimal:
        return self.variant.final_price if self.variant else self.product.price

    @property
    def total(self) -> Decimal:
        return self.unit_price * self.quantity

    @property
    def variant_name(self) -> str:
        return self.variant.name if self.variant else ""


class Cart:
    def __init__(self, request):
        self.session = request.session
        self.data = self.session.get(SESSION_KEY) or {}
        self._lines = None

    @staticmethod
    def make_key(product_id, variant_id=None):
        return f"{product_id}:{variant_id or 0}"

    def add(self, product, variant=None, quantity=1):
        key = self.make_key(product.pk, variant.pk if variant else None)
        item = self.data.get(key, {"product": product.pk, "variant": variant.pk if variant else None, "qty": 0})
        item["qty"] = max(1, min(MAX_QTY, item["qty"] + quantity))
        self.data[key] = item
        self._save()

    def set_quantity(self, key, quantity):
        if key not in self.data:
            return
        if quantity <= 0:
            self.remove(key)
            return
        self.data[key]["qty"] = min(MAX_QTY, quantity)
        self._save()

    def remove(self, key):
        if self.data.pop(key, None) is not None:
            self._save()

    def clear(self):
        self.data = {}
        self._save()

    def _save(self):
        self.session[SESSION_KEY] = self.data
        self.session.modified = True
        self._lines = None

    @property
    def lines(self) -> list[CartLine]:
        if self._lines is None:
            product_ids = {i["product"] for i in self.data.values()}
            variant_ids = {i["variant"] for i in self.data.values() if i["variant"]}
            products = {
                p.pk: p for p in Product.objects.active().filter(pk__in=product_ids, is_available=True)
                .prefetch_related("images")
            }
            variants = {v.pk: v for v in ProductVariant.objects.filter(pk__in=variant_ids, is_active=True)}
            lines, stale = [], []
            for key, item in self.data.items():
                product = products.get(item["product"])
                variant = variants.get(item["variant"]) if item["variant"] else None
                if not product or (item["variant"] and (not variant or variant.product_id != product.pk)):
                    stale.append(key)  # product hidden, sold out or variant removed
                    continue
                lines.append(CartLine(key, product, variant, item["qty"]))
            if stale:
                for key in stale:
                    self.data.pop(key, None)
                self.session[SESSION_KEY] = self.data
                self.session.modified = True
            self._lines = lines
        return self._lines

    @property
    def count(self) -> int:
        return sum(i["qty"] for i in self.data.values())

    @property
    def total(self) -> Decimal:
        return sum((line.total for line in self.lines), Decimal("0"))

    def __len__(self):
        return len(self.data)

    def __bool__(self):
        return bool(self.data)
