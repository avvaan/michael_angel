"""Fill an empty database with demo categories, products and pages.

    python manage.py seed_demo          # only if the catalog is empty
    python manage.py seed_demo --force  # add even if products exist
"""

from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.catalog.models import Category, Product, ProductVariant
from apps.pages.models import Page, SiteSettings

CATALOG = [
    ("Crib Bedding Sets", "Cotton, sateen and muslin bedding for cribs and big-kid beds.", [
        ("Cloud Muslin Crib Bedding Set", "boy", "89.00", True, "4-layer cotton muslin",
         [("Standard crib 28×52 in", None), ("Mini crib 24×38 in", "79.00"), ("Twin", "119.00")]),
        ("Daisy Sateen Crib Bedding Set", "girl", "99.00", True, "100% cotton sateen",
         [("Standard crib 28×52 in", None), ("Mini crib 24×38 in", "89.00")]),
        ("Starry Night Crib Set with Bumper", "unisex", "149.00", False, "Cotton poplin, hypoallergenic fill",
         [("Standard crib 28×52 in", None), ("Mini crib 24×38 in", "139.00")]),
        ("Little Foxes Twin Bedding Set", "boy", "79.00", False, "100% cotton percale", [("Twin", None)]),
    ]),
    ("Knitted Baby Blankets", "Merino and cotton blankets for the stroller, the hospital ride home and the crib.", [
        ("Cable Knit Merino Baby Blanket", "unisex", "119.00", True, "100% merino wool",
         [("30×40 in", None), ("40×48 in", "139.00")]),
        ("Blush Pom-Pom Baby Blanket", "girl", "109.00", False, "60% cotton, 40% acrylic", [("30×40 in", None)]),
        ("Sky Chunky Knit Baby Blanket", "boy", "129.00", True, "Chunky merino wool", []),
    ]),
    ("Baptism & Christening", "Christening outfits, hooded towels and keepsakes.", [
        ("Angel Christening Outfit for Boys", "boy", "139.00", True, "Cotton, lace, hand embroidery",
         [("0–3 months", None), ("3–6 months", None), ("6–12 months", "149.00")]),
        ("Lily Christening Gown", "girl", "159.00", False, "Cotton batiste, cotton lace",
         [("0–6 months", None), ("6–12 months", None)]),
        ("Personalized Christening Towel", "unisex", "69.00", False, "100% cotton terry, name embroidery", []),
    ]),
    ("Pillows", "Decorative pillows for the nursery and pillows for sleep.", [
        ("Cloud Nursery Pillow", "unisex", "39.00", True, "Cotton, hypoallergenic fill", []),
        ("Star Pillow", "girl", "35.00", False, "Velour", [("Pink", None), ("Dusty rose", None)]),
        ("Teddy Bear Toddler Pillow", "boy", "45.00", False, "Sateen, bamboo fiber fill", []),
    ]),
]

PAGES = [
    ("Shipping & Payment", "shipping",
     "We accept Visa, Mastercard, American Express, Apple Pay and Google Pay through Stripe.\n\n"
     "We ship to all 50 states via USPS or UPS with tracking. Made-to-order items ship in 5–10 business days."),
    ("Returns & Exchanges", "returns",
     "You can return unused items in their original condition within 14 days of delivery. "
     "Personalized items and custom sizes are made just for you and cannot be returned."),
    ("Privacy Policy", "privacy",
     "We use your information only to fulfil your order and to contact you about it. Card payments are processed "
     "by Stripe; we never see or store your card details."),
]

DESCRIPTION = (
    "Soft, breathable and kind to delicate skin, it only gets softer with every wash.\n\n"
    "Sewn by hand in our family workshop. Add your baby's name in embroidery for a one-of-a-kind gift."
)


class Command(BaseCommand):
    help = "Create demo catalog data"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, force=False, **options):
        if Product.objects.exists() and not force:
            self.stdout.write(self.style.WARNING("Products already exist; use --force to add demo data anyway."))
            return
        for order, (cat_name, cat_desc, products) in enumerate(CATALOG):
            category, _ = Category.objects.get_or_create(name=cat_name, defaults={"description": cat_desc,
                                                                                  "order": order})
            for name, gender, price, is_new, composition, variants in products:
                product = Product.objects.create(
                    category=category, name=name, gender=gender, price=Decimal(price), is_new=is_new,
                    composition=composition,
                    short_description="Handmade in our workshop. Name embroidery available.",
                    description=DESCRIPTION,
                    care="Gentle machine wash at 85 °F. Do not bleach. Lay flat to dry.",
                )
                for i, (vname, vprice) in enumerate(variants):
                    ProductVariant.objects.create(product=product, name=vname, order=i,
                                                  price=Decimal(vprice) if vprice else None)
        for i, (title, slug, content) in enumerate(PAGES):
            Page.objects.get_or_create(slug=slug, defaults={"title": title, "content": content, "order": i})
        site = SiteSettings.load()
        if not site.email:
            site.email = "hello@milangel.us"
            site.instagram = "https://instagram.com/"
            site.save()
        self.stdout.write(self.style.SUCCESS(f"Demo data created: {Product.objects.count()} products."))
