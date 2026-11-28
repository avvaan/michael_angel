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
