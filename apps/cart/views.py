from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.catalog.models import Product, ProductVariant

from .cart import Cart


def _wants_json(request):
    return request.headers.get("x-requested-with") == "fetch"


def _qty(request, default=1):
    try:
        return int(request.POST.get("quantity", default))
    except (TypeError, ValueError):
        return default


def cart_detail(request):
    cart = Cart(request)
    return render(request, "cart/cart.html", {"cart": cart, "lines": cart.lines})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product.objects.active(), pk=product_id)
    cart = Cart(request)
    if not product.is_available:
        messages.error(request, "Sorry, this item is out of stock.")
        return redirect(product)

    variants = product.active_variants()
    variant = None
    if variants:
        variant_id = request.POST.get("variant")
        variant = ProductVariant.objects.filter(pk=variant_id, product=product, is_active=True).first() \
            if variant_id else None
        if variant is None:
            if _wants_json(request):
                return JsonResponse({"ok": False, "error": "Please choose an option"}, status=400)
            messages.error(request, "Please choose a size or option.")
            return redirect(product)

    cart.add(product, variant, max(1, _qty(request)))
    if _wants_json(request):
        return JsonResponse({"ok": True, "count": cart.count})
    messages.success(request, f"{product.name} was added to your cart.")
    next_url = request.POST.get("next")
    if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
        return redirect(next_url)
    return redirect("cart:detail")


@require_POST
def cart_update(request, key):
    cart = Cart(request)
    cart.set_quantity(key, _qty(request, 0))
    return redirect("cart:detail")


@require_POST
def cart_remove(request, key):
    Cart(request).remove(key)
    return redirect("cart:detail")
