from django.conf import settings

from apps.catalog.models import Category

from . import seo
from .models import Page, SiteSettings


def site(request):
    site_settings = SiteSettings.load()
    return {
        "site": site_settings,
        "site_url": settings.SITE_URL,
        "shop_name": settings.SHOP_NAME,
        "nav_categories": Category.objects.filter(is_active=True),
        "footer_pages": Page.objects.filter(show_in_footer=True),
        # Pages may override these via their own context.
        "canonical_url": settings.SITE_URL + request.path,
        "share_image": seo.default_share_image(site_settings),
    }
