from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import F, Min, Prefetch, Q
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, render
from django.urls import reverse

from .models import Category, Product, ProductVariant

SORT_OPTIONS = {
    "new": ("Newest", ["-created_at"]),
    "price_asc": ("Price: low to high", ["sort_price", "-created_at"]),
    "price_desc": ("Price: high to low", ["-sort_price", "-created_at"]),
}
PER_PAGE = 12


def product_cards(qs):
    """Annotate products with the lowest purchasable price and prefetch what cards need."""
    return (
        qs.select_related("category")
        .prefetch_related("images", Prefetch("variants", queryset=ProductVariant.objects.filter(is_active=True)))
        .annotate(
            sort_price=Coalesce(
                Min(Coalesce("variants__price", "price"), filter=Q(variants__is_active=True)),
                F("price"),
            )
        )
    )


def product_list(request, slug=None):
    category = None
    products = Product.objects.active()
    if slug:
        category = get_object_or_404(Category, slug=slug, is_active=True)
        products = products.filter(category=category)

    query = request.GET.get("q", "").strip()
    if query:
        products = products.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
            | Q(composition__icontains=query)
            | Q(category__name__icontains=query)
        )

    gender = request.GET.get("gender", "")
    if gender in Product.Gender.values:
        # A "boy" filter still shows universal sets — they suit both.
        products = products.filter(gender__in=[gender, Product.Gender.UNISEX] if gender != "unisex" else [gender])

    sort = request.GET.get("sort", "new")
    if sort not in SORT_OPTIONS:
        sort = "new"
    products = product_cards(products).order_by(*SORT_OPTIONS[sort][1])

    page = Paginator(products, PER_PAGE).get_page(request.GET.get("page"))

    params = request.GET.copy()
    params.pop("page", None)

    from apps.pages import seo  # local import: apps.pages.seo imports this module

    base_url = category.get_absolute_url() if category else reverse("catalog:list")
    canonical = settings.SITE_URL + base_url + (f"?page={page.number}" if page.number > 1 else "")
    crumbs = [("Home", "/"), ("Shop", reverse("catalog:list"))]
    if category:
        crumbs.append((category.name, base_url))
    listing_name = category.name if category else "All products"

    return render(request, "catalog/product_list.html", {
        "canonical_url": canonical,
        "noindex": bool(query),
        "seo_title": (category.meta_title or category.name) if category else "Shop All Handmade Baby Bedding & Blankets",
        "seo_description": (
            (category.meta_description or seo.describe(category.description)) if category
            else "Shop handmade crib bedding, knitted baby blankets, christening outfits and nursery pillows. "
                 "Natural fabrics, gift-ready packaging, US shipping."
        ),
        "jsonld": seo.graph(seo.breadcrumbs_ld(crumbs), seo.item_list_ld(page.object_list, listing_name)),
        "category": category,
        "page": page,
        "products": page.object_list,
        "query": query,
        "gender": gender,
        "sort": sort,
        "sort_options": [(k, v[0]) for k, v in SORT_OPTIONS.items()],
        "gender_options": [("", "All")] + list(Product.Gender.choices),
        "querystring": params.urlencode(),
    })


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.active().select_related("category").prefetch_related(
            "images", Prefetch("variants", queryset=ProductVariant.objects.filter(is_active=True))
        ),
        slug=slug,
    )
    related = product_cards(
        Product.objects.active().filter(category=product.category).exclude(pk=product.pk)
    ).order_by("?")[:4]
    from apps.pages import seo

    images = list(product.images.all())
    crumbs = [("Home", "/"), ("Shop", reverse("catalog:list")),
              (product.category.name, product.category.get_absolute_url()), (product.name, product.get_absolute_url())]
    return render(request, "catalog/product_detail.html", {
        "seo_title": product.meta_title or product.name,
        "seo_description": product.meta_description or seo.describe(product.short_description or product.description),
        **({"share_image": seo.absolute(images[0].image.url)} if images else {}),
        "jsonld": seo.graph(seo.product_ld(product), seo.breadcrumbs_ld(crumbs)),
        "product": product,
        "variants": product.active_variants(),
        "related": related,
    })
