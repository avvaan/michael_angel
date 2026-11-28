"""SEO helpers: absolute URLs, schema.org JSON-LD, sitemaps, robots.txt and the Google Merchant feed."""

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.text import Truncator
from django.views.decorators.cache import cache_page

from apps.catalog.models import Category, Product
from apps.catalog.views import product_cards

from .models import Page, SiteSettings

RETURN_DAYS = 14


def absolute(path: str) -> str:
    if not path:
        return ""
    if path.startswith(("http://", "https://")):
        return path
    return settings.SITE_URL + (path if path.startswith("/") else "/" + path)


def describe(text: str, length: int = 160) -> str:
    return Truncator(" ".join(strip_tags(text or "").split())).chars(length)


def default_share_image(site: SiteSettings) -> str:
    return absolute(site.og_image.url) if site.og_image else absolute(static("img/og-default.png"))


# --- JSON-LD builders ----------------------------------------------------------------------------

def organization_ld(site: SiteSettings) -> dict:
    data = {
        "@type": "Organization",
        "@id": settings.SITE_URL + "/#organization",
        "name": settings.SHOP_NAME,
        "url": settings.SITE_URL + "/",
        "logo": absolute(static("img/logo-512.png")),
    }
    same_as = [url for _, _, url in site.socials]
    if same_as:
        data["sameAs"] = same_as
    contact = {k: v for k, v in {"email": site.email, "telephone": site.phone}.items() if v}
    if contact:
        data["contactPoint"] = {"@type": "ContactPoint", "contactType": "customer service",
                                "areaServed": "US", "availableLanguage": "English", **contact}
    return data


def website_ld() -> dict:
    return {
        "@type": "WebSite",
        "@id": settings.SITE_URL + "/#website",
        "url": settings.SITE_URL + "/",
        "name": settings.SHOP_NAME,
        "inLanguage": "en-US",
        "publisher": {"@id": settings.SITE_URL + "/#organization"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {"@type": "EntryPoint",
                       "urlTemplate": settings.SITE_URL + reverse("catalog:list") + "?q={search_term_string}"},
            "query-input": "required name=search_term_string",
        },
    }


def breadcrumbs_ld(items: list[tuple[str, str]]) -> dict:
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": absolute(url)}
            for i, (name, url) in enumerate(items, start=1)
        ],
    }


def _shipping_and_returns() -> dict:
    return {
        "shippingDetails": {
            "@type": "OfferShippingDetails",
            "shippingDestination": {"@type": "DefinedRegion", "addressCountry": "US"},
            "deliveryTime": {
                "@type": "ShippingDeliveryTime",
                "handlingTime": {"@type": "QuantitativeValue", "minValue": 2, "maxValue": 10, "unitCode": "DAY"},
                "transitTime": {"@type": "QuantitativeValue", "minValue": 2, "maxValue": 6, "unitCode": "DAY"},
            },
        },
        "hasMerchantReturnPolicy": {
            "@type": "MerchantReturnPolicy",
            "applicableCountry": "US",
            "returnPolicyCategory": "https://schema.org/MerchantReturnFiniteReturnWindow",
            "merchantReturnDays": RETURN_DAYS,
            "returnMethod": "https://schema.org/ReturnByMail",
        },
    }


def product_ld(product: Product) -> dict:
    url = absolute(product.get_absolute_url())
    availability = "https://schema.org/InStock" if product.is_available else "https://schema.org/OutOfStock"
    images = [absolute(img.image.url) for img in product.images.all()]
    variants = product.active_variants()
    prices = sorted({v.final_price for v in variants}) or [product.price]

    if len(prices) > 1:
        offers = {"@type": "AggregateOffer", "lowPrice": f"{prices[0]:.2f}", "highPrice": f"{prices[-1]:.2f}",
                  "offerCount": len(variants)}
    else:
        offers = {"@type": "Offer", "price": f"{prices[0]:.2f}"}
    offers.update({
        "priceCurrency": "USD",
        "availability": availability,
        "itemCondition": "https://schema.org/NewCondition",
        "url": url,
        "seller": {"@id": settings.SITE_URL + "/#organization"},
        **_shipping_and_returns(),
    })

    data = {
        "@type": "Product",
        "@id": url + "#product",
        "name": product.name,
        "url": url,
        "description": describe(product.description or product.short_description, 5000),
        "brand": {"@type": "Brand", "name": settings.SHOP_NAME},
        "category": product.category.name,
        "sku": f"MA-{product.pk:05d}",
        "offers": offers,
    }
    if images:
        data["image"] = images
    if product.composition:
        data["material"] = product.composition
    if product.gender != Product.Gender.UNISEX:
        data["audience"] = {"@type": "PeopleAudience", "suggestedGender": "male" if product.gender == "boy" else "female"}
    return data


def item_list_ld(products, name: str) -> dict:
    return {
        "@type": "ItemList",
        "name": name,
        "itemListElement": [
            {"@type": "ListItem", "position": i, "url": absolute(p.get_absolute_url()), "name": p.name}
            for i, p in enumerate(products, start=1)
        ],
    }


def graph(*nodes) -> dict:
    return {"@context": "https://schema.org", "@graph": [n for n in nodes if n]}


# --- Sitemaps ----------------------------------------------------------------------------------------

class _SiteSitemap(Sitemap):
    def get_domain(self, site=None):
        return settings.SITE_URL.split("://", 1)[1]

    def get_protocol(self, protocol=None):
        return settings.SITE_URL.split("://", 1)[0]


class StaticSitemap(_SiteSitemap):
    changefreq = "weekly"

    def items(self):
        return [("pages:home", 1.0), ("catalog:list", 0.9), ("pages:about", 0.5)]

    def location(self, item):
        return reverse(item[0])

    def priority(self, item):
        return item[1]


class CategorySitemap(_SiteSitemap):
    changefreq = "weekly"
    priority = 0.8

    def items(self):
        return Category.objects.filter(is_active=True)

    def lastmod(self, obj):
        return obj.updated_at


class ProductSitemap(_SiteSitemap):
    changefreq = "weekly"
    priority = 0.7

    def items(self):
        return Product.objects.active().order_by("pk")

    def lastmod(self, obj):
        return obj.updated_at


class PageSitemap(_SiteSitemap):
    changefreq = "monthly"
    priority = 0.3

    def items(self):
        return Page.objects.all()

    def lastmod(self, obj):
        return obj.updated_at


SITEMAPS = {"static": StaticSitemap, "categories": CategorySitemap, "products": ProductSitemap,
            "pages": PageSitemap}


# --- robots.txt and Google Merchant feed --------------------------------------------------------------

def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /cart/",
        "Disallow: /checkout/",
        "Disallow: /order/",
        "Disallow: /stripe/",
        "Disallow: /subscribe/",
        "Disallow: /*?*sort=",
        "Disallow: /*?*q=",
        "",
        f"Sitemap: {settings.SITE_URL}{reverse('sitemap')}",
    ]
    return HttpResponse("\n".join(lines) + "\n", content_type="text/plain")


@cache_page(60 * 30)
def google_merchant_feed(request):
    """Product feed for Google Merchant Center (free listings in Google Shopping)."""
    products = product_cards(Product.objects.active()).order_by("pk")
    items = []
    for p in products:
        images = [absolute(i.image.url) for i in p.images.all()]
        if not images:
            continue  # Google rejects items without an image
        items.append({
            "id": f"MA-{p.pk:05d}",
            "title": p.name[:150],
            "description": describe(p.description or p.short_description or p.name, 5000),
            "link": absolute(p.get_absolute_url()),
            "image": images[0],
            "extra_images": images[1:10],
            "availability": "in_stock" if p.is_available else "out_of_stock",
            "price": f"{p.sort_price:.2f} USD",
            "gender": {"boy": "male", "girl": "female"}.get(p.gender, "unisex"),
            "product_type": p.category.name,
            "material": p.composition,
        })
    xml = render_to_string("seo/google_feed.xml", {"items": items, "shop_name": settings.SHOP_NAME,
                                                     "site_url": settings.SITE_URL})
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
