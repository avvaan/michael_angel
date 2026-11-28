from django.db import models
from django.urls import reverse


class SiteSettings(models.Model):
    """Single-row table with texts and contacts editable in the admin."""

    hero_title = models.CharField("заголовок на главной", max_length=200,
                                  default="Нежность, в которую хочется укутать")
    hero_subtitle = models.CharField("подзаголовок на главной", max_length=300, blank=True,
                                     default="Детское постельное бельё, вязаные пледы и всё для таинства "
                                             "крещения — шьём и вяжем вручную из натуральных материалов.")
    hero_image = models.ImageField("фото на главной", upload_to="site/", blank=True)
    about_title = models.CharField("заголовок «О нас»", max_length=200, default="О нас")
    about_text = models.TextField("текст «О нас»", blank=True)
    about_image = models.ImageField("фото «О нас»", upload_to="site/", blank=True)

    phone = models.CharField("телефон", max_length=40, blank=True)
    email = models.EmailField("email", blank=True)
    address = models.CharField("адрес / город", max_length=255, blank=True)
    working_hours = models.CharField("часы работы", max_length=120, blank=True)

    instagram = models.URLField("Instagram", blank=True)
    facebook = models.URLField("Facebook", blank=True)
    telegram = models.URLField("Telegram", blank=True)
    whatsapp = models.URLField("WhatsApp", blank=True, help_text="Например: https://wa.me/49123456789")
    tiktok = models.URLField("TikTok", blank=True)
    pinterest = models.URLField("Pinterest", blank=True)

    class Meta:
        verbose_name = "настройки сайта"
        verbose_name_plural = "настройки сайта"

    def __str__(self):
        return "Настройки сайта"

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

    title = models.CharField("заголовок", max_length=200)
    slug = models.SlugField("адрес (slug)", unique=True)
    content = models.TextField("текст", help_text="Пустая строка — новый абзац.")
    show_in_footer = models.BooleanField("ссылка в подвале", default=True)
    order = models.PositiveIntegerField("порядок", default=0)

    class Meta:
        ordering = ["order", "title"]
        verbose_name = "страница"
        verbose_name_plural = "страницы"

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("pages:page", args=[self.slug])


class Subscriber(models.Model):
    email = models.EmailField("email", unique=True)
    is_active = models.BooleanField("активен", default=True)
    created_at = models.DateTimeField("подписан", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "подписчик"
        verbose_name_plural = "подписка на новинки"

    def __str__(self):
        return self.email


class ContactMessage(models.Model):
    name = models.CharField("имя", max_length=100)
    contact = models.CharField("email или телефон", max_length=150)
    message = models.TextField("сообщение")
    is_handled = models.BooleanField("обработано", default=False)
    created_at = models.DateTimeField("получено", auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "сообщение"
        verbose_name_plural = "обратная связь"

    def __str__(self):
        return f"{self.name}: {self.message[:40]}"
