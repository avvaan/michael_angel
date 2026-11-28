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
    name = models.CharField("name", max_length=120)
    slug = models.SlugField("URL slug", max_length=140, unique=True, blank=True,
                            help_text="Filled in automatically if left blank.")
    description = models.TextField("description", blank=True)
    image = models.ImageField("cover image", upload_to="categories/", blank=True)
    order = models.PositiveIntegerField("sort order", default=0)
    is_active = models.BooleanField("visible", default=True)
    meta_title = models.CharField("SEO title", max_length=70, blank=True,
                                  help_text="Shown in Google results and the browser tab. Up to ~60 characters. "
                                            "Leave blank to use the name.")
    meta_description = models.CharField("SEO description", max_length=170, blank=True,
                                        help_text="Snippet under the title in Google. 120–160 characters.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "category"
        verbose_name_plural = "categories"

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
        BOY = "boy", "For boys"
        GIRL = "girl", "For girls"
        UNISEX = "unisex", "Unisex"

    category = models.ForeignKey(Category, verbose_name="category", on_delete=models.PROTECT,
                                 related_name="products")
    name = models.CharField("name", max_length=200)
    slug = models.SlugField("URL slug", max_length=220, unique=True, blank=True,
                            help_text="Filled in automatically if left blank.")
    gender = models.CharField("for", max_length=10, choices=Gender.choices, default=Gender.UNISEX)
    short_description = models.CharField("short description", max_length=255, blank=True)
    description = models.TextField("description", blank=True)
    composition = models.CharField("materials", max_length=255, blank=True)
    care = models.TextField("care instructions", blank=True)
    price = models.DecimalField("price, $", max_digits=10, decimal_places=2,
                                help_text="Base price. A variant can override it.")
    old_price = models.DecimalField("compare-at price, $", max_digits=10, decimal_places=2, null=True, blank=True,
                                    help_text="Shown crossed out when set.")
    is_active = models.BooleanField("visible", default=True)
    is_available = models.BooleanField("in stock", default=True)
    is_new = models.BooleanField("new arrival", default=False)
    meta_title = models.CharField("SEO title", max_length=70, blank=True,
                                  help_text="Shown in Google results and the browser tab. Up to ~60 characters. "
                                            "Leave blank to use the name.")
    meta_description = models.CharField("SEO description", max_length=170, blank=True,
                                        help_text="Snippet under the title in Google. 120–160 characters.")
    created_at = models.DateTimeField("created", auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "product"
        verbose_name_plural = "products"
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
    image = models.ImageField("photo", upload_to="products/%Y/%m/")
    alt = models.CharField("alt text", max_length=200, blank=True)
    order = models.PositiveIntegerField("sort order", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "photo"
        verbose_name_plural = "photos"

    def __str__(self):
        return self.alt or f"Photo of {self.product}"


class ProductVariant(models.Model):
    """A purchasable option of a product: size, colour, set composition…"""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    name = models.CharField("option", max_length=120, help_text="For example: “Crib 28×52 in” or “Blue, Twin”.")
    sku = models.CharField("SKU", max_length=60, blank=True)
    price = models.DecimalField("price, $", max_digits=10, decimal_places=2, null=True, blank=True,
                                help_text="Leave blank to use the product price.")
    is_active = models.BooleanField("available", default=True)
    order = models.PositiveIntegerField("sort order", default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "variant (size / option)"
        verbose_name_plural = "variants (sizes / options)"

    def __str__(self):
        return f"{self.product.name} — {self.name}"

    @property
    def final_price(self) -> Decimal:
        return self.price if self.price is not None else self.product.price
