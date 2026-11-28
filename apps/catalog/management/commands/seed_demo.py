"""Fill an empty database with demo categories, products and pages.

    python manage.py seed_demo          # only if the catalog is empty
    python manage.py seed_demo --force  # add even if products exist
"""

from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.catalog.models import Category, Product, ProductVariant
from apps.pages.models import Page, SiteSettings

CATALOG = [
    ("Комплекты постельного белья", "Хлопок, сатин и муслин. Для кроватки и подростковой кровати.", [
        ("Комплект «Облачко» из муслина", "boy", "89.00", True, "Муслин 100% хлопок, 4 слоя",
         [("60×120 (кроватка)", None), ("70×140 (кроватка)", "95.00"), ("1-спальный", "119.00")]),
        ("Комплект «Ромашки» из сатина", "girl", "99.00", True, "Сатин 100% хлопок",
         [("60×120 (кроватка)", None), ("70×140 (кроватка)", "105.00")]),
        ("Комплект «Звёздная ночь» с бортиками", "unisex", "149.00", False, "Поплин, наполнитель холлофайбер",
         [("Кроватка 120×60", None), ("Кроватка 140×70", "159.00")]),
        ("Комплект «Лисички» для подростка", "boy", "79.00", False, "Перкаль 100% хлопок", [("1,5-спальный", None)]),
    ]),
    ("Одеяла вязанные", "Пледы из мериноса и хлопка — в коляску, на выписку и в кроватку.", [
        ("Плед «Косы» из мериноса", "unisex", "119.00", True, "Меринос 100%",
         [("80×100", None), ("100×120", "139.00")]),
        ("Плед «Пудра» с помпонами", "girl", "109.00", False, "Хлопок 60%, акрил 40%", [("80×100", None)]),
        ("Плед «Небо» крупной вязки", "boy", "129.00", True, "Шерсть мериноса, крупная вязка", []),
    ]),
    ("Все для таинства крещения", "Крестильные наборы, полотенца-уголки и рубашки.", [
        ("Крестильный набор «Ангел» для мальчика", "boy", "139.00", True, "Хлопок, кружево, вышивка",
         [("0–3 мес", None), ("3–6 мес", None), ("6–12 мес", "149.00")]),
        ("Крестильное платье «Лилия»", "girl", "159.00", False, "Батист, хлопковое кружево",
         [("0–6 мес", None), ("6–12 мес", None)]),
        ("Крыжма с вышивкой имени", "unisex", "69.00", False, "Махра 100% хлопок, вышивка", []),
    ]),
    ("Подушки для дома", "Декоративные подушки и подушки для сна.", [
        ("Подушка «Облако»", "unisex", "39.00", True, "Хлопок, холлофайбер", []),
        ("Подушка-звезда", "girl", "35.00", False, "Велюр", [("Розовая", None), ("Пудровая", None)]),
        ("Подушка «Мишка» для сна", "boy", "45.00", False, "Сатин, бамбуковое волокно", []),
    ]),
]

PAGES = [
    ("Доставка и оплата", "delivery",
     "Оплата онлайн картой Visa / Mastercard, Apple Pay или Google Pay через Stripe.\n\n"
     "Доставляем только по США (USPS / UPS) с трек-номером. Срок изготовления изделий под заказ — 5–10 рабочих дней."),
    ("Обмен и возврат", "returns",
     "Вы можете вернуть товар надлежащего качества в течение 14 дней с момента получения. "
     "Изделия, сшитые по индивидуальным меркам или с вышивкой имени, возврату не подлежат."),
    ("Политика конфиденциальности", "privacy",
     "Мы используем ваши данные только для выполнения заказа и связи с вами. Данные карты обрабатывает Stripe — "
     "мы их не видим и не храним."),
]


class Command(BaseCommand):
    help = "Create demo catalog data"

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, force=False, **options):
        if Product.objects.exists() and not force:
            self.stdout.write(self.style.WARNING("Products already exist — use --force to add demo data anyway."))
            return
        for order, (cat_name, cat_desc, products) in enumerate(CATALOG):
            category, _ = Category.objects.get_or_create(name=cat_name, defaults={"description": cat_desc,
                                                                                  "order": order})
            for name, gender, price, is_new, composition, variants in products:
                product = Product.objects.create(
                    category=category, name=name, gender=gender, price=Decimal(price), is_new=is_new,
                    composition=composition,
                    short_description="Шьём вручную в нашей мастерской. Можно добавить вышивку имени.",
                    description="Мягкий, дышащий и приятный к коже комплект, который становится только лучше "
                                "после каждой стирки.\n\nПодходит для чувствительной кожи малышей.",
                    care="Деликатная стирка при 30 °C, не отбеливать, сушить в расправленном виде.",
                )
                for i, (vname, vprice) in enumerate(variants):
                    ProductVariant.objects.create(product=product, name=vname, order=i,
                                                  price=Decimal(vprice) if vprice else None)
        for i, (title, slug, content) in enumerate(PAGES):
            Page.objects.get_or_create(slug=slug, defaults={"title": title, "content": content, "order": i})
        site = SiteSettings.load()
        if not site.email:
            site.email = "hello@example.com"
            site.instagram = "https://instagram.com/"
            site.save()
        self.stdout.write(self.style.SUCCESS(f"Demo data created: {Product.objects.count()} products."))
