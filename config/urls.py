from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.templatetags.static import static as static_url
from django.urls import include, path, re_path
from django.views.static import serve as serve_media
from django.views.decorators.cache import cache_page
from django.views.generic import RedirectView

from apps.pages import seo


class FaviconRedirect(RedirectView):
    permanent = True

    def get_redirect_url(self, *args, **kwargs):
        # Resolved per request: with the manifest storage the hashed name exists only after collectstatic.
        return static_url("img/favicon.svg")


favicon = FaviconRedirect.as_view()

admin.site.site_header = "Milangel shop admin"
admin.site.site_title = "Milangel"
admin.site.index_title = "Shop"

urlpatterns = [
    path("favicon.ico", favicon),
    path("robots.txt", seo.robots_txt),
    path("sitemap.xml", cache_page(60 * 60)(sitemap), {"sitemaps": seo.SITEMAPS}, name="sitemap"),
    path("feeds/google-merchant.xml", seo.google_merchant_feed, name="google_feed"),
    path("admin/", admin.site.urls),
    path("cart/", include("apps.cart.urls")),
    path("", include("apps.orders.urls")),
    path("", include("apps.catalog.urls")),
    path("", include("apps.pages.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
elif settings.SERVE_MEDIA:
    # No nginx in front (Cloudflare Tunnel): let Django serve uploaded photos. Cloudflare caches them.
    urlpatterns += [re_path(r"^media/(?P<path>.*)$", serve_media, {"document_root": settings.MEDIA_ROOT})]
