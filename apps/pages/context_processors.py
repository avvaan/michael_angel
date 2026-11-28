from apps.catalog.models import Category

from .models import Page, SiteSettings


def site(request):
    return {
        "site": SiteSettings.load(),
        "nav_categories": Category.objects.filter(is_active=True),
        "footer_pages": Page.objects.filter(show_in_footer=True),
    }
