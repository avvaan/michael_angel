from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product, ProductImage, ProductVariant


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "order", "is_active", "product_count"]
    list_editable = ["order", "is_active"]
    prepopulated_fields = {"slug": ["name"]}
    fieldsets = [
        (None, {"fields": ["name", "slug", "description", "image", "order", "is_active"]}),
        ("SEO", {"fields": ["meta_title", "meta_description"]}),
    ]

    @admin.display(description="products")
    def product_count(self, obj):
        return obj.products.count()


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1
    fields = ["preview", "image", "alt", "order"]
    readonly_fields = ["preview"]

    @admin.display(description="")
    def preview(self, obj):
        if obj.pk and obj.image:
            return format_html('<img src="{}" style="height:64px;border-radius:6px">', obj.image.url)
        return ""


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1
    fields = ["name", "sku", "price", "is_active", "order"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["thumb", "name", "category", "gender", "price", "is_active", "is_available", "is_new"]
    list_display_links = ["thumb", "name"]
    list_editable = ["price", "is_active", "is_available", "is_new"]
    list_filter = ["category", "gender", "is_active", "is_available", "is_new"]
    search_fields = ["name", "description", "variants__sku"]
    prepopulated_fields = {"slug": ["name"]}
    inlines = [ProductImageInline, ProductVariantInline]
    fieldsets = [
        (None, {"fields": ["name", "slug", "category", "gender"]}),
        ("Price & availability", {"fields": ["price", "old_price", "is_available", "is_active", "is_new"]}),
        ("Description", {"fields": ["short_description", "description", "composition", "care"]}),
        ("SEO", {"fields": ["meta_title", "meta_description"],
                 "description": "Optional. Blank fields fall back to the product name and short description."}),
    ]

    @admin.display(description="")
    def thumb(self, obj):
        img = obj.main_image
        if img:
            return format_html('<img src="{}" style="height:48px;width:48px;object-fit:cover;border-radius:6px">',
                               img.image.url)
        return "—"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("category").prefetch_related("images")
