from django.conf import settings
from django.http import HttpResponsePermanentRedirect


class CanonicalHostMiddleware:
    """301-redirect www.<domain> to the canonical SITE_URL host (one host for SEO)."""

    def __init__(self, get_response):
        self.get_response = get_response
        self.canonical_host = settings.SITE_URL.split("://", 1)[1]

    def __call__(self, request):
        host = request.get_host().split(":")[0]
        if host == "www." + self.canonical_host:
            return HttpResponsePermanentRedirect(settings.SITE_URL + request.get_full_path())
        return self.get_response(request)
