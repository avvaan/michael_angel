"""Stripe Checkout integration.

Stripe's hosted Checkout page accepts cards, Apple Pay and Google Pay out of
the box (enable the wallets in the Stripe Dashboard → Settings → Payment methods).
"""

import logging

import stripe
from django.conf import settings
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from .models import Order
from .notifications import send_order_paid_emails

log = logging.getLogger(__name__)


class PaymentsNotConfigured(Exception):
    pass


def client() -> stripe.StripeClient:
    if not settings.STRIPE_SECRET_KEY:
        raise PaymentsNotConfigured("STRIPE_SECRET_KEY is not set")
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY)


def to_minor_units(amount) -> int:
    return int((amount * 100).quantize(1))


def create_checkout_session(order: Order, request) -> str:
    """Create a Stripe Checkout Session for the order and return its URL."""
    line_items = [
        {
            "quantity": item.quantity,
            "price_data": {
                "currency": order.currency,
                "unit_amount": to_minor_units(item.price),
                "product_data": {
                    "name": item.product_name + (f" — {item.variant_name}" if item.variant_name else ""),
                },
            },
        }
        for item in order.items.all()
    ]
    success_url = request.build_absolute_uri(reverse("orders:success", args=[order.token]))
    cancel_url = request.build_absolute_uri(reverse("orders:cancelled", args=[order.token]))
    session = client().v1.checkout.sessions.create(params={
        "mode": "payment",
        "line_items": line_items,
        "customer_email": order.email,
        "client_reference_id": str(order.pk),
        "metadata": {"order_id": str(order.pk), "order_token": str(order.token)},
        "success_url": success_url + "?session_id={CHECKOUT_SESSION_ID}",
        "cancel_url": cancel_url,
        "locale": "auto",
    })
    order.stripe_session_id = session.id
    order.save(update_fields=["stripe_session_id", "updated_at"])
    return session.url


def mark_paid(order_id, session_id: str, payment_intent: str = "") -> Order | None:
    """Idempotently mark an order paid. Returns the order if it changed state."""
    with transaction.atomic():
        order = Order.objects.select_for_update().filter(pk=order_id).first()
        if order is None or order.is_paid:
            return None
        if order.stripe_session_id and order.stripe_session_id != session_id:
            log.warning("Order %s: session mismatch %s != %s", order.pk, order.stripe_session_id, session_id)
            return None
        order.status = Order.Status.PAID
        order.paid_at = timezone.now()
        order.stripe_payment_intent = payment_intent or ""
        order.save(update_fields=["status", "paid_at", "stripe_payment_intent", "updated_at"])
    transaction.on_commit(lambda: send_order_paid_emails(order))
    return order


def sync_from_session(order: Order, session_id: str) -> None:
    """Called on the success page so the customer sees "paid" even before the webhook lands."""
    if order.is_paid or not session_id or session_id != order.stripe_session_id:
        return
    try:
        session = client().v1.checkout.sessions.retrieve(session_id)
    except (stripe.StripeError, PaymentsNotConfigured):
        log.exception("Could not retrieve Stripe session %s", session_id)
        return
    if session.payment_status == "paid":
        mark_paid(order.pk, session.id, _payment_intent_id(session))


def _payment_intent_id(session) -> str:
    pi = getattr(session, "payment_intent", None)
    if pi is None:
        return ""
    return pi if isinstance(pi, str) else getattr(pi, "id", "")
