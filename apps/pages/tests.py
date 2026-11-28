from django.test import TestCase
from django.urls import reverse

from .models import ContactMessage, Subscriber


class PagesTests(TestCase):
    def test_subscribe(self):
        self.client.post(reverse("pages:subscribe"), {"email": "Mom@Example.com"})
        self.client.post(reverse("pages:subscribe"), {"email": "mom@example.com"})
        self.assertEqual(list(Subscriber.objects.values_list("email", flat=True)), ["mom@example.com"])

    def test_contact_form(self):
        r = self.client.post(reverse("pages:about"), {"name": "Ira", "contact": "ira@example.com", "message": "Hi"})
        self.assertRedirects(r, reverse("pages:about"))
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_contact_honeypot(self):
        self.client.post(reverse("pages:about"), {"name": "Bot", "contact": "x", "message": "spam", "website": "x"})
        self.assertEqual(ContactMessage.objects.count(), 0)


import json
import re
from decimal import Decimal

from django.test import override_settings

from apps.catalog.models import Category, Product, ProductVariant


def jsonld_types(html):
    types = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S):
        for node in json.loads(block)["@graph"]:
            types.append(node["@type"])
    return types


@override_settings(SITE_URL="https://milangel.us")
class SeoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cat = Category.objects.create(name="Crib Bedding Sets", meta_description="Soft crib bedding.")
        cls.product = Product.objects.create(category=cls.cat, name="Cloud Set", price=Decimal("89"),
                                             short_description="A soft set </script><b>")
        ProductVariant.objects.create(product=cls.product, name="Mini", price=Decimal("79"))
        ProductVariant.objects.create(product=cls.product, name="Twin", price=Decimal("119"))

    def test_home_meta_and_structured_data(self):
        html = self.client.get("/").content.decode()
        self.assertIn('<link rel="canonical" href="https://milangel.us/">', html)
        self.assertIn('property="og:image" content="https://milangel.us/static/img/og-default.png"', html)
        self.assertIn('<html lang="en-US">', html)
        self.assertEqual(set(jsonld_types(html)), {"Organization", "WebSite"})

    def test_product_structured_data(self):
        r = self.client.get(self.product.get_absolute_url())
        html = r.content.decode()
        self.assertIn("<title>Cloud Set | Milangel</title>", html)
        self.assertIn('property="og:type" content="product"', html)
        self.assertNotIn("</script><b>", html.split("<body>")[0].split("application/ld+json")[1])
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.S)
        product = json.loads(blocks[0])["@graph"][0]
        self.assertEqual(product["@type"], "Product")
        self.assertEqual(product["offers"]["@type"], "AggregateOffer")
        self.assertEqual(product["offers"]["lowPrice"], "79.00")
        self.assertEqual(product["offers"]["highPrice"], "119.00")
        self.assertEqual(product["offers"]["priceCurrency"], "USD")
        self.assertIn("BreadcrumbList", jsonld_types(html))

    def test_category_canonical_ignores_filters(self):
        html = self.client.get(self.cat.get_absolute_url() + "?gender=boy&sort=price_asc").content.decode()
        self.assertIn(f'<link rel="canonical" href="https://milangel.us{self.cat.get_absolute_url()}">', html)
        self.assertIn('content="Soft crib bedding."', html)

    def test_search_and_cart_are_noindex(self):
        self.assertContains(self.client.get("/catalog/?q=cloud"), 'name="robots" content="noindex, follow"')
        self.assertContains(self.client.get("/cart/"), 'name="robots" content="noindex, nofollow"')

    def test_sitemap(self):
        xml = self.client.get("/sitemap.xml").content.decode()
        self.assertIn("<loc>https://milangel.us/</loc>", xml)
        self.assertIn(f"<loc>https://milangel.us{self.product.get_absolute_url()}</loc>", xml)
        self.assertIn(f"<loc>https://milangel.us{self.cat.get_absolute_url()}</loc>", xml)

    def test_robots(self):
        txt = self.client.get("/robots.txt").content.decode()
        self.assertIn("Disallow: /checkout/", txt)
        self.assertIn("Sitemap: https://milangel.us/sitemap.xml", txt)

    def test_google_feed_is_valid_xml(self):
        from xml.etree import ElementTree
        r = self.client.get("/feeds/google-merchant.xml")
        ElementTree.fromstring(r.content)  # raises if malformed
        self.assertEqual(r.status_code, 200)

    def test_404_page(self):
        self.assertContains(self.client.get("/product/missing/"), "could not find", status_code=404)


@override_settings(SITE_URL="https://milangel.us", ALLOWED_HOSTS=["milangel.us", "www.milangel.us"])
class CanonicalHostTests(TestCase):
    def test_www_redirects_to_apex(self):
        r = self.client.get("/catalog/?sort=new", HTTP_HOST="www.milangel.us")
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r["Location"], "https://milangel.us/catalog/?sort=new")


class UrlconfImportTests(TestCase):
    def test_urlconf_does_not_touch_static_storage_at_import(self):
        import importlib

        import config.urls
        with override_settings(STORAGES={
            "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
            "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"},
        }):
            importlib.reload(config.urls)  # would raise "Missing staticfiles manifest entry"
        importlib.reload(config.urls)
