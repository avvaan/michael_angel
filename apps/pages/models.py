from django.db import models
from django.urls import reverse


class SiteSettings(models.Model):
    """Single-row table with texts and contacts editable in the admin."""

    hero_title = models.CharField("home page headline", max_length=200,
                                  default="Softness you will want to wrap them in")
    hero_subtitle = models.CharField("home page subheading", max_length=300, blank=True,
                                     default="Crib bedding, knitted blankets and christening sets, "
                                             "sewn and knitted by hand from natural materials.")
    hero_image = models.ImageField("home page photo", upload_to="site/", blank=True)
    about_title = models.CharField("About headline", max_length=200, default="Our story")
    about_text = models.TextField("About text", blank=True)
    about_image = models.ImageField("About photo", upload_to="site/", blank=True)

    phone = models.CharField("phone", max_length=40, blank=True)
    email = models.EmailField("email", blank=True)
    address = models.CharField("location", max_length=255, blank=True)
    working_hours = models.CharField("hours", max_length=120, blank=True)

    instagram = models.URLField("Instagram", blank=True)
    facebook = models.URLField("Facebook", blank=True)
    telegram = models.URLField("Telegram", blank=True)
    whatsapp = models.URLField("WhatsApp", blank=True, help_text="For example: https://wa.me/15551234567")
    tiktok = models.URLField("TikTok", blank=True)
    pinterest = models.URLField("Pinterest", blank=True)

    seo_title = models.CharField("home page SEO title", max_length=70, blank=True,
                                 default="Handmade Baby Bedding, Knitted Blankets & Christening Outfits")
    seo_description = models.CharField(
        "default SEO description", max_length=170, blank=True,
        default="Handmade crib bedding, merino baby blankets and christening outfits sewn from natural fabrics. "
                "Gift-ready packaging, name embroidery, shipping across the US.")
    og_image = models.ImageField("social share image", upload_to="site/", blank=True,
                                 help_text="1200×630 px. Used when a page is shared on Facebook, Pinterest, iMessage.")
    google_site_verification = models.CharField("Google Search Console verification code", max_length=100,
                                                blank=True, help_text="Only the content=\"…\" value.")
    bing_site_verification = models.CharField("Bing Webmaster verification code", max_length=100, blank=True)
    ga4_measurement_id = models.CharField("Google Analytics 4 ID", max_length=20, blank=True,
                                          help_text="Looks like G-XXXXXXXXXX.")

    class Meta:
        verbose_name = "site settings"
        verbose_name_plural = "site settings"

    def __str__(self):
        return "Site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    @property
    def socials(self):
        names = [("instagram", "Instagram"), ("facebook", "Facebook"), ("telegram", "Telegram"),
                 ("whatsapp", "WhatsApp"), ("tiktok", "TikTok"), ("pinterest", "Pinterest")]
        return [(key, label, getattr(self, key)) for key, label in names if getattr(self, key)]


class Page(models.Model):
    """Simple text pages: delivery, returns, privacy policy, terms."""

    title = models.CharField("title", max_length=200)
    slug = models.SlugField("URL slug", unique=True)
    content = models.TextField("text", help_text="Leave an empty line to start a new paragraph.")
    show_in_footer = models.BooleanField("link in footer", default=True)
    order = models.PositiveIntegerField("sort order", default=0)
    meta_description = models.CharField("SEO description", max_length=170, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "title"]
        verbose_name = "page"
        verbose_name_plural = "pages"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("pages:page", args=[self.slug])


class Subscriber(models.Model):
    email = models.EmailField("email", unique=True)
    is_active = models.BooleanField("active", default=True)
    created_at = models.DateTimeField("subscribed", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "subscriber"
        verbose_name_plural = "newsletter subscribers"

    def __str__(self):
        return self.email


class ContactMessage(models.Model):
    name = models.CharField("your name", max_length=100)
    contact = models.CharField("email or phone", max_length=150)
    message = models.TextField("message")
    is_handled = models.BooleanField("handled", default=False)
    created_at = models.DateTimeField("received", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "message"
        verbose_name_plural = "contact messages"

    def __str__(self):
        return f"{self.name}: {self.message[:40]}"
