import logging

import stripe
from django.conf import settings
from django.contrib import messages
from django.db import transaction
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from apps.cart.cart import Cart

from . import payments
from .forms import CheckoutForm
from .models import Order, OrderItem

log = logging.getLogger(__name__)


def checkout(request):
    cart = Cart(request)
    lines = cart.lines
    if not lines:
        messages.info(request, "Your cart is empty.")
        return redirect("cart:detail")

    form = CheckoutForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            order = form.save(commit=False)
            order.currency = settings.SHOP_CURRENCY
            order.save()
            OrderItem.objects.bulk_create([
                OrderItem(
                    order=order, product=line.product, variant=line.variant,
                    product_name=line.product.name, variant_name=line.variant_name,
                    price=line.unit_price, quantity=line.quantity,
                )
                for line in lines
            ])
            order.recalc_total()
            order.save(update_fields=["total"])
        request.session["last_order"] = str(order.token)
        try:
            return redirect(payments.create_checkout_session(order, request))
        except payments.PaymentsNotConfigured:
            log.error("Stripe is not configured; order %s left pending", order.pk)
            messages.error(request, "Online payment is temporarily unavailable. We saved your order and will contact you.")
            return redirect(order)
        except stripe.StripeError:
            log.exception("Stripe error for order %s", order.pk)
            messages.error(request, "We could not open the payment page. Please try again in a minute.")

    return render(request, "orders/checkout.html", {"form": form, "lines": lines, "cart": cart})


def order_success(request, token):
    order = get_object_or_404(Order.objects.prefetch_related("items"), token=token)
    payments.sync_from_session(order, request.GET.get("session_id", ""))
    order.refresh_from_db()
    if order.is_paid and request.session.get("last_order") == str(order.token):
        Cart(request).clear()
    return render(request, "orders/success.html", {"order": order, "items": order.items.all()})


def order_cancelled(request, token):
    get_object_or_404(Order, token=token)
    messages.info(request, "Payment was cancelled. Your items are still in the cart whenever you are ready.")
    return redirect("cart:detail")


@csrf_exempt
@require_POST
def stripe_webhook(request):
    if not settings.STRIPE_WEBHOOK_SECRET:
        log.error("Stripe webhook received but STRIPE_WEBHOOK_SECRET is not set")
        return HttpResponse(status=500)
    try:
        event = stripe.Webhook.construct_event(
            request.body, request.headers.get("stripe-signature"), settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponseBadRequest("invalid signature")

    event = event.to_dict()  # StripeObject is not a dict in stripe-python >= 13
    if event["type"] in ("checkout.session.completed", "checkout.session.async_payment_succeeded"):
        session = event["data"]["object"]
        order_id = (session.get("metadata") or {}).get("order_id") or session.get("client_reference_id")
        if session.get("payment_status") == "paid" and order_id:
            payments.mark_paid(order_id, session["id"], session.get("payment_intent") or "")
    elif event["type"] == "checkout.session.expired":
        session = event["data"]["object"]
        Order.objects.filter(stripe_session_id=session["id"], status=Order.Status.PENDING) \
            .update(status=Order.Status.CANCELLED)
    return HttpResponse(status=200)
