
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.catalog.models import Category, Product
from apps.catalog.views import product_cards

from . import seo
from .forms import ContactForm, SubscribeForm
from .models import Page, SiteSettings, Subscriber


def home(request):
    products = Product.objects.active()
    site = SiteSettings.load()
    return render(request, "pages/home.html", {
        "seo_title": site.seo_title,
        "seo_description": site.seo_description,
        "jsonld": seo.graph(seo.organization_ld(site), seo.website_ld()),
        "categories": Category.objects.filter(is_active=True),
        "new_products": product_cards(products.filter(is_new=True)).order_by("-created_at")[:8]
        or product_cards(products).order_by("-created_at")[:8],
    })


def about(request):
    form = ContactForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        msg = form.save()
        notify = settings.SHOP_ORDER_NOTIFY_EMAIL
        if notify:
            send_mail(f"Website message from {msg.name}", f"{msg.contact}\n\n{msg.message}",
                      settings.DEFAULT_FROM_EMAIL, [notify], fail_silently=True)
        messages.success(request, "Thank you! We will get back to you soon.")
        return redirect("pages:about")
    return render(request, "pages/about.html", {
        "form": form,
        "seo_title": "About Us & Contact",
        "seo_description": "Meet the family workshop behind Milangel: handmade baby bedding, blankets and "
                           "christening outfits. Questions, custom sizes or name embroidery? Get in touch.",
        "jsonld": seo.graph(seo.organization_ld(SiteSettings.load()),
                            seo.breadcrumbs_ld([("Home", "/"), ("About", request.path)])),
    })


def page(request, slug):
    obj = get_object_or_404(Page, slug=slug)
    return render(request, "pages/page.html", {
        "page": obj,
        "seo_title": obj.title,
        "seo_description": obj.meta_description or seo.describe(obj.content),
        "jsonld": seo.graph(seo.breadcrumbs_ld([("Home", "/"), (obj.title, obj.get_absolute_url())])),
    })


@require_POST
def subscribe(request):
    form = SubscribeForm(request.POST)
    if form.is_valid():
        sub, created = Subscriber.objects.get_or_create(email=form.cleaned_data["email"].lower())
        if not sub.is_active:
            sub.is_active = True
            sub.save(update_fields=["is_active"])
        messages.success(request, f"You are subscribed! New arrivals will go to {sub.email}.")
    else:
        messages.error(request, "Please check your email address.")
    back = request.META.get("HTTP_REFERER", "/")
    if not url_has_allowed_host_and_scheme(back, {request.get_host()}, request.is_secure()):
        back = "/"
    return redirect(back)
