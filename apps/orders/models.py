import uuid
from decimal import Decimal

from django.core.validators import RegexValidator
from django.db import models
from django.urls import reverse

from .us import US_STATES, ZIP_REGEX


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Awaiting payment"
        PAID = "paid", "Paid"
        SHIPPED = "shipped", "Shipped"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    status = models.CharField("status", max_length=20, choices=Status.choices, default=Status.PENDING,
                              db_index=True)

    first_name = models.CharField("first name", max_length=80)
    last_name = models.CharField("last name", max_length=80)
    email = models.EmailField("email")
    phone = models.CharField("phone", max_length=40)
    country = models.CharField("country", max_length=2, default="US", editable=False)
    state = models.CharField("state", max_length=2, choices=US_STATES)
    city = models.CharField("city", max_length=100)
    postal_code = models.CharField("ZIP code", max_length=10,
                                   validators=[RegexValidator(ZIP_REGEX, "Enter a ZIP code like 12345 or 12345-6789.")])
    address = models.CharField("street address", max_length=255)
    address2 = models.CharField("apt, suite, etc.", max_length=100, blank=True)
    comment = models.TextField("order notes", blank=True)

    currency = models.CharField("currency", max_length=3)
    total = models.DecimalField("total", max_digits=10, decimal_places=2, default=Decimal("0"))

    stripe_session_id = models.CharField(max_length=255, blank=True, db_index=True)
    stripe_payment_intent = models.CharField(max_length=255, blank=True)
    paid_at = models.DateTimeField("paid at", null=True, blank=True)
    created_at = models.DateTimeField("created", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "order"
        verbose_name_plural = "orders"

    def __str__(self):
        return f"Order #{self.number}"

    @property
    def number(self):
        return f"{self.pk:05d}" if self.pk else "—"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def shipping_address(self):
        street = self.address + (f", {self.address2}" if self.address2 else "")
        return f"{street}, {self.city}, {self.state} {self.postal_code}"

    @property
    def is_paid(self):
        return self.paid_at is not None

    def get_absolute_url(self):
        return reverse("orders:success", args=[self.token])

    def recalc_total(self):
        self.total = sum((i.total for i in self.items.all()), Decimal("0"))


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey("catalog.Product", on_delete=models.SET_NULL, null=True, blank=True,
                                verbose_name="product")
    variant = models.ForeignKey("catalog.ProductVariant", on_delete=models.SET_NULL, null=True, blank=True,
                                verbose_name="variant")
    # Snapshots, so the order stays readable if the product is edited or deleted.
    product_name = models.CharField("product", max_length=200)
    variant_name = models.CharField("variant", max_length=120, blank=True)
    price = models.DecimalField("price", max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField("qty")

    class Meta:
        verbose_name = "item"
        verbose_name_plural = "order items"

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"

    @property
    def total(self):
        return self.price * self.quantity
