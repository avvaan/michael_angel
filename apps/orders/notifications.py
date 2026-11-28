import logging

from django.conf import settings
from django.core.mail import send_mail
from django.template.loader import render_to_string

log = logging.getLogger(__name__)


def send_order_paid_emails(order):
    ctx = {"order": order, "items": order.items.all(), "shop_name": settings.SHOP_NAME}
    try:
        send_mail(
            subject=f"{settings.SHOP_NAME}: заказ №{order.number} оплачен",
            message=render_to_string("emails/order_paid_customer.txt", ctx),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.email],
        )
        if settings.SHOP_ORDER_NOTIFY_EMAIL:
            send_mail(
                subject=f"Новый оплаченный заказ №{order.number} — {order.total} {order.currency.upper()}",
                message=render_to_string("emails/order_paid_admin.txt", ctx),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[settings.SHOP_ORDER_NOTIFY_EMAIL],
            )
    except Exception:  # never let email problems break the payment flow
        log.exception("Failed to send emails for order %s", order.pk)
