import csv

from django.contrib import admin
from django.http import HttpResponse

from .models import ContactMessage, Page, SiteSettings, Subscriber


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    fieldsets = [
        ("Home page", {"fields": ["hero_title", "hero_subtitle", "hero_image"]}),
        ("About", {"fields": ["about_title", "about_text", "about_image"]}),
        ("Contact", {"fields": ["phone", "email", "address", "working_hours"]}),
        ("Social links", {"fields": ["instagram", "facebook", "telegram", "whatsapp", "tiktok", "pinterest"]}),
        ("SEO & analytics", {"fields": ["seo_title", "seo_description", "og_image", "google_site_verification",
                                        "bing_site_verification", "ga4_measurement_id"]}),
    ]

    def has_add_permission(self, request):
        return not SiteSettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ["title", "slug", "show_in_footer", "order"]
    list_editable = ["show_in_footer", "order"]
    prepopulated_fields = {"slug": ["title"]}


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ["email", "is_active", "created_at"]
    list_filter = ["is_active"]
    search_fields = ["email"]
    actions = ["export_csv"]

    @admin.action(description="Export to CSV")
    def export_csv(self, request, queryset):
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = 'attachment; filename="subscribers.csv"'
        writer = csv.writer(response)
        writer.writerow(["email", "active", "subscribed_at"])
        for s in queryset:
            writer.writerow([s.email, s.is_active, s.created_at.isoformat()])
        return response


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["name", "contact", "short", "is_handled", "created_at"]
    list_editable = ["is_handled"]
    list_filter = ["is_handled"]
    readonly_fields = ["name", "contact", "message", "created_at"]

    @admin.display(description="message")
    def short(self, obj):
        return obj.message[:80]
