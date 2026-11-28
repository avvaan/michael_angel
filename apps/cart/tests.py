from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Category, Product, ProductVariant


class CartTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Bedding")
        cls.plain = Product.objects.create(category=cat, name="Pillow", price=Decimal("20"))
        cls.sized = Product.objects.create(category=cat, name="Set", price=Decimal("80"))
        cls.small = ProductVariant.objects.create(product=cls.sized, name="S")
        cls.large = ProductVariant.objects.create(product=cls.sized, name="L", price=Decimal("100"))

    def test_add_and_total(self):
        self.client.post(reverse("cart:add", args=[self.plain.pk]), {"quantity": 2})
        self.client.post(reverse("cart:add", args=[self.sized.pk]), {"variant": self.large.pk})
        r = self.client.get(reverse("cart:detail"))
        self.assertEqual(r.context["cart"].total, Decimal("140"))
        self.assertEqual(r.context["cart_count"], 3)

    def test_variant_required(self):
        r = self.client.post(reverse("cart:add", args=[self.sized.pk]), HTTP_X_REQUESTED_WITH="fetch")
        self.assertEqual(r.status_code, 400)

    def test_variant_from_other_product_rejected(self):
        other = ProductVariant.objects.create(product=self.plain, name="X")
        self.client.post(reverse("cart:add", args=[self.sized.pk]), {"variant": other.pk})
        self.assertEqual(self.client.get(reverse("cart:detail")).context["cart_count"], 0)

    def test_update_and_remove(self):
        self.client.post(reverse("cart:add", args=[self.plain.pk]))
        key = f"{self.plain.pk}:0"
        self.client.post(reverse("cart:update", args=[key]), {"quantity": 5})
        self.assertEqual(self.client.get(reverse("cart:detail")).context["cart_count"], 5)
        self.client.post(reverse("cart:remove", args=[key]))
        self.assertEqual(self.client.get(reverse("cart:detail")).context["cart_count"], 0)

    def test_hidden_product_drops_from_cart(self):
        self.client.post(reverse("cart:add", args=[self.plain.pk]))
        Product.objects.filter(pk=self.plain.pk).update(is_active=False)
        self.assertEqual(self.client.get(reverse("cart:detail")).context["lines"], [])

    def test_open_redirect_blocked(self):
        r = self.client.post(reverse("cart:add", args=[self.plain.pk]), {"next": "https://evil.example"})
        self.assertEqual(r.url, reverse("cart:detail"))
