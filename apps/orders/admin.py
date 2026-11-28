from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    fields = ["product_name", "variant_name", "price", "quantity", "product"]
    readonly_fields = ["product_name", "variant_name", "price", "quantity", "product"]
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["__str__", "created_at", "full_name", "email", "total", "currency", "status", "paid_at"]
    list_filter = ["status", "created_at", "state"]
    list_editable = ["status"]
    search_fields = ["id", "first_name", "last_name", "email", "phone", "stripe_session_id"]
    date_hierarchy = "created_at"
    inlines = [OrderItemInline]
    readonly_fields = ["token", "total", "currency", "paid_at", "stripe_session_id", "stripe_payment_intent",
                       "created_at"]
    fieldsets = [
        (None, {"fields": ["status", "total", "currency", "paid_at", "created_at"]}),
        ("Покупатель", {"fields": ["first_name", "last_name", "email", "phone"]}),
        ("Доставка", {"fields": ["address", "address2", "city", "state", "postal_code", "comment"]}),
        ("Stripe", {"classes": ["collapse"], "fields": ["stripe_session_id", "stripe_payment_intent", "token"]}),
    ]
