from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Category, Product, ProductVariant


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.bedding = Category.objects.create(name="Bedding")
        cls.pillows = Category.objects.create(name="Pillows")
        cls.cheap = Product.objects.create(category=cls.bedding, name="Cheap boy set", gender="boy", price=Decimal("50"))
        cls.dear = Product.objects.create(category=cls.bedding, name="Dear girl set", gender="girl", price=Decimal("90"))
        cls.uni = Product.objects.create(category=cls.pillows, name="Cloud pillow", gender="unisex", price=Decimal("70"))
        # Variant makes the "girl" set purchasable from 30 — sort must use the lowest real price.
        ProductVariant.objects.create(product=cls.dear, name="Small", price=Decimal("30"))
        Product.objects.create(category=cls.bedding, name="Hidden", price=Decimal("1"), is_active=False)

    def names(self, url):
        return [p.name for p in self.client.get(url).context["products"]]

    def test_slug_generated(self):
        self.assertEqual(self.cheap.slug, "cheap-boy-set")
        p = Product.objects.create(category=self.bedding, name="Плед «Косы» из мериноса", price=1)
        self.assertEqual(p.slug, "pled-kosy-iz-merinosa")
        p2 = Product.objects.create(category=self.bedding, name="Плед «Косы» из мериноса", price=1)
        self.assertEqual(p2.slug, "pled-kosy-iz-merinosa-2")

    def test_list_hides_inactive(self):
        self.assertNotIn("Hidden", self.names(reverse("catalog:list")))

    def test_category_filter(self):
        self.assertEqual(set(self.names(reverse("catalog:category", args=[self.pillows.slug]))), {"Cloud pillow"})

    def test_gender_filter_includes_unisex(self):
        self.assertEqual(set(self.names(reverse("catalog:list") + "?gender=boy")), {"Cheap boy set", "Cloud pillow"})
        self.assertEqual(set(self.names(reverse("catalog:list") + "?gender=unisex")), {"Cloud pillow"})

    def test_sort_by_price(self):
        asc = self.names(reverse("catalog:list") + "?sort=price_asc")
        self.assertEqual(asc, ["Dear girl set", "Cheap boy set", "Cloud pillow"])
        desc = self.names(reverse("catalog:list") + "?sort=price_desc")
        self.assertEqual(desc, list(reversed(asc)))

    def test_search(self):
        self.assertEqual(self.names(reverse("catalog:list") + "?q=pillow"), ["Cloud pillow"])

    def test_product_page(self):
        r = self.client.get(self.dear.get_absolute_url())
        self.assertContains(r, "Dear girl set")
        self.assertContains(r, 'name="variant"')

    def test_pages_render(self):
        for url in [reverse("pages:home"), reverse("pages:about"), reverse("cart:detail")]:
            self.assertEqual(self.client.get(url).status_code, 200, url)


class MoneyFilterTests(TestCase):
    def test_usd_format(self):
        from .templatetags.shop import money
        self.assertEqual(money(Decimal("119")), "$119")
        self.assertEqual(money(Decimal("1234.5")), "$1,234.50")
        self.assertEqual(money(Decimal("99.99")), "$99.99")
        self.assertEqual(money(None), "")
