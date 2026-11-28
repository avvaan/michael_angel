from decimal import Decimal

from django.db import models
from django.urls import reverse
from django.utils.text import slugify


TRANSLIT = dict(zip(
    "абвгдеёжзийклмнопрстуфхцчшщъыьэюяіїєґ",
    ["a", "b", "v", "g", "d", "e", "e", "zh", "z", "i", "y", "k", "l", "m", "n", "o", "p", "r", "s", "t", "u",
     "f", "kh", "ts", "ch", "sh", "shch", "", "y", "", "e", "yu", "ya", "i", "yi", "ye", "g"],
))


def transliterate(value: str) -> str:
    return "".join(TRANSLIT.get(ch, TRANSLIT.get(ch.lower(), ch)) for ch in value)


def unique_slug(instance, value, max_length=200):
    """Build a Latin slug from `value` (Cyrillic is transliterated) unique for the instance's model."""
    base = (slugify(transliterate(value)) or "item")[: max_length - 8].strip("-")
    slug, n = base, 2
    model = type(instance)
    while model.objects.filter(slug=slug).exclude(pk=instance.pk).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


class Category(models.Model):
    name = models.CharField("название", max_length=120)
    slug = models.SlugField("адрес (slug)", max_length=140, unique=True, blank=True,
                            help_text="Заполнится автоматически, если оставить пустым.")
    description = models.TextField("описание", blank=True)
    image = models.ImageField("обложка", upload_to="categories/", blank=True)
    order = models.PositiveIntegerField("порядок", default=0)
    is_active = models.BooleanField("показывать", default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "категория"
        verbose_name_plural = "категории"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, 140)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:category", args=[self.slug])


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True, category__is_active=True)


class Product(models.Model):
    class Gender(models.TextChoices):
        BOY = "boy", "Для мальчика"
        GIRL = "girl", "Для девочки"
        UNISEX = "unisex", "Универсальный"

    category = models.ForeignKey(Category, verbose_name="категория", on_delete=models.PROTECT,
                                 related_name="products")
    name = models.CharField("название", max_length=200)
    slug = models.SlugField("адрес (slug)", max_length=220, unique=True, blank=True,
                            help_text="Заполнится автоматически, если оставить пустым.")
    gender = models.CharField("для кого", max_length=10, choices=Gender.choices, default=Gender.UNISEX)
    short_description = models.CharField("коротко", max_length=255, blank=True)
    description = models.TextField("описание", blank=True)
    composition = models.CharField("состав / материал", max_length=255, blank=True)
    care = models.TextField("уход", blank=True)
    price = models.DecimalField("цена", max_digits=10, decimal_places=2,
                                help_text="Базовая цена. У варианта можно указать свою.")
    old_price = models.DecimalField("старая цена", max_digits=10, decimal_places=2, null=True, blank=True,
                                    help_text="Если заполнена — показывается зачёркнутой.")
    is_active = models.BooleanField("показывать", default=True)
    is_available = models.BooleanField("в наличии", default=True)
    is_new = models.BooleanField("новинка", default=False)
    created_at = models.DateTimeField("создан", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "товар"
        verbose_name_plural = "товары"
        indexes = [models.Index(fields=["is_active", "price"])]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name, 220)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("catalog:product", args=[self.slug])

    @property
    def main_image(self):
        images = list(self.images.all())
        return images[0] if images else None

    def active_variants(self):
        return [v for v in self.variants.all() if v.is_active]

    @property
    def min_price(self):
        prices = [v.final_price for v in self.active_variants()] or [self.price]
        return min(prices)

    @property
    def has_price_range(self):
        prices = {v.final_price for v in self.active_variants()}
        return len(prices) > 1

    @property
    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return int(round((1 - self.price / self.old_price) * 100))
        return 0


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField("фото", upload_to="products/%Y/%m/")
    alt = models.CharField("подпись", max_length=200, blank=True)
    order = models.PositiveIntegerField("порядок", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "фото"
        verbose_name_plural = "фото"

    def __str__(self):
        return self.alt or f"Фото {self.product}"


class ProductVariant(models.Model):
    """A purchasable option of a product: size, colour, set composition…"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    name = models.CharField("вариант", max_length=120, help_text="Например: «100×140 см» или «Голубой, 1,5-спальный».")
    sku = models.CharField("артикул", max_length=60, blank=True)
    price = models.DecimalField("цена", max_digits=10, decimal_places=2, null=True, blank=True,
                                help_text="Пусто — используется цена товара.")
    is_active = models.BooleanField("доступен", default=True)
    order = models.PositiveIntegerField("порядок", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "вариант (размер / параметры)"
        verbose_name_plural = "варианты (размеры / параметры)"

    def __str__(self):
        return f"{self.product.name} — {self.name}"

    @property
    def final_price(self) -> Decimal:
        return self.price if self.price is not None else self.product.price
