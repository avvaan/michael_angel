
from django.conf import settings
from django.contrib import messages
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.catalog.models import Category, Product
from apps.catalog.views import product_cards

from .forms import ContactForm, SubscribeForm
from .models import Page, Subscriber


def home(request):
    products = Product.objects.active()
    return render(request, "pages/home.html", {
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
            send_mail(f"Сообщение с сайта от {msg.name}", f"{msg.contact}\n\n{msg.message}",
                      settings.DEFAULT_FROM_EMAIL, [notify], fail_silently=True)
        messages.success(request, "Спасибо! Мы ответим вам в ближайшее время.")
        return redirect("pages:about")
    return render(request, "pages/about.html", {"form": form})


def page(request, slug):
    return render(request, "pages/page.html", {"page": get_object_or_404(Page, slug=slug)})


@require_POST
def subscribe(request):
    form = SubscribeForm(request.POST)
    if form.is_valid():
        sub, created = Subscriber.objects.get_or_create(email=form.cleaned_data["email"].lower())
        if not sub.is_active:
            sub.is_active = True
            sub.save(update_fields=["is_active"])
        messages.success(request, "Готово! Будем присылать новинки на " + sub.email)
    else:
        messages.error(request, "Проверьте адрес email.")
    back = request.META.get("HTTP_REFERER", "/")
    if not url_has_allowed_host_and_scheme(back, {request.get_host()}, request.is_secure()):
        back = "/"
    return redirect(back)
