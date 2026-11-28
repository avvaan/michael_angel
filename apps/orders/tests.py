from decimal import Decimal
from types import SimpleNamespace
from unittest import mock

from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.catalog.models import Category, Product, ProductVariant

from .models import Order

CHECKOUT_DATA = {
    "first_name": "Anna", "last_name": "Muster", "email": "anna@example.com", "phone": "+49 151 000",
    "address": "123 Main St", "address2": "Apt 4B", "city": "Brooklyn", "state": "NY", "postal_code": "11201",
    "agree": "on",
}


@override_settings(STRIPE_SECRET_KEY="sk_test_dummy", STRIPE_WEBHOOK_SECRET="whsec_dummy",
                   SHOP_ORDER_NOTIFY_EMAIL="owner@example.com")
class CheckoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cat = Category.objects.create(name="Bedding")
        cls.product = Product.objects.create(category=cat, name="Set", price=Decimal("80"))
        cls.variant = ProductVariant.objects.create(product=cls.product, name="L", price=Decimal("99.50"))

    def fill_cart(self):
        self.client.post(reverse("cart:add", args=[self.product.pk]), {"variant": self.variant.pk, "quantity": 2})

    def fake_client(self):
        client = mock.MagicMock()
        client.v1.checkout.sessions.create.return_value = SimpleNamespace(id="cs_test_1", url="https://checkout.stripe.test/1")
        return client

    def test_checkout_creates_order_and_redirects_to_stripe(self):
        self.fill_cart()
        fake = self.fake_client()
        with mock.patch("apps.orders.payments.stripe.StripeClient", return_value=fake):
            r = self.client.post(reverse("orders:checkout"), CHECKOUT_DATA)
        self.assertRedirects(r, "https://checkout.stripe.test/1", fetch_redirect_response=False)
        order = Order.objects.get()
        self.assertEqual(order.total, Decimal("199.00"))
        self.assertEqual(order.stripe_session_id, "cs_test_1")
        self.assertEqual(order.currency, "usd")
        self.assertEqual(order.country, "US")
        self.assertEqual(order.shipping_address, "123 Main St, Apt 4B, Brooklyn, NY 11201")
        params = fake.v1.checkout.sessions.create.call_args.kwargs["params"]
        self.assertEqual(params["line_items"][0]["price_data"]["currency"], "usd")
        self.assertEqual(params["line_items"][0]["price_data"]["unit_amount"], 9950)
        self.assertEqual(params["line_items"][0]["quantity"], 2)
        self.assertEqual(params["metadata"]["order_id"], str(order.pk))

    def test_checkout_requires_agreement(self):
        self.fill_cart()
        data = {**CHECKOUT_DATA}
        data.pop("agree")
        r = self.client.post(reverse("orders:checkout"), data)
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Order.objects.exists())

    def test_checkout_rejects_bad_zip_and_missing_state(self):
        self.fill_cart()
        r = self.client.post(reverse("orders:checkout"), {**CHECKOUT_DATA, "postal_code": "1234", "state": ""})
        self.assertEqual(r.status_code, 200)
        self.assertIn("postal_code", r.context["form"].errors)
        self.assertIn("state", r.context["form"].errors)
        self.assertFalse(Order.objects.exists())

    def test_empty_cart_redirects(self):
        self.assertRedirects(self.client.get(reverse("orders:checkout")), reverse("cart:detail"))

    def make_order(self):
        self.fill_cart()
        with mock.patch("apps.orders.payments.stripe.StripeClient", return_value=self.fake_client()):
            self.client.post(reverse("orders:checkout"), CHECKOUT_DATA)
        return Order.objects.get()

    def post_webhook(self, event):
        with mock.patch("apps.orders.views.stripe.Webhook.construct_event",
                        return_value=mock.Mock(to_dict=lambda: event)):
            return self.client.post(reverse("orders:stripe_webhook"), b"{}", content_type="application/json",
                                    HTTP_STRIPE_SIGNATURE="t=1,v1=x")

    def test_webhook_marks_paid_once_and_emails(self):
        order = self.make_order()
        event = {"type": "checkout.session.completed", "data": {"object": {
            "id": "cs_test_1", "payment_status": "paid", "payment_intent": "pi_1",
            "metadata": {"order_id": str(order.pk)},
        }}}
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(self.post_webhook(event).status_code, 200)
            self.post_webhook(event)  # Stripe may retry; must stay idempotent
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PAID)
        self.assertEqual(order.stripe_payment_intent, "pi_1")
        self.assertEqual(sorted(m.to[0] for m in mail.outbox), ["anna@example.com", "owner@example.com"])

    def test_webhook_rejects_wrong_session(self):
        order = self.make_order()
        self.post_webhook({"type": "checkout.session.completed", "data": {"object": {
            "id": "cs_other", "payment_status": "paid", "metadata": {"order_id": str(order.pk)}}}})
        order.refresh_from_db()
        self.assertFalse(order.is_paid)

    def test_webhook_bad_signature(self):
        r = self.client.post(reverse("orders:stripe_webhook"), b"{}", content_type="application/json",
                             HTTP_STRIPE_SIGNATURE="bad")
        self.assertEqual(r.status_code, 400)

    def test_success_page_syncs_and_clears_cart(self):
        order = self.make_order()
        fake = mock.MagicMock()
        fake.v1.checkout.sessions.retrieve.return_value = SimpleNamespace(
            id="cs_test_1", payment_status="paid", payment_intent="pi_9")
        with mock.patch("apps.orders.payments.stripe.StripeClient", return_value=fake):
            r = self.client.get(order.get_absolute_url() + "?session_id=cs_test_1")
        self.assertContains(r, "оплачен")
        self.assertEqual(self.client.get(reverse("cart:detail")).context["cart_count"], 0)

    @override_settings(STRIPE_SECRET_KEY="")
    def test_checkout_without_stripe_keeps_order(self):
        self.fill_cart()
        r = self.client.post(reverse("orders:checkout"), CHECKOUT_DATA)
        order = Order.objects.get()
        self.assertRedirects(r, order.get_absolute_url(), fetch_redirect_response=False)
        self.assertEqual(order.status, Order.Status.PENDING)
