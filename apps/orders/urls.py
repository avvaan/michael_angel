from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("checkout/", views.checkout, name="checkout"),
    path("order/<uuid:token>/", views.order_success, name="success"),
    path("order/<uuid:token>/cancelled/", views.order_cancelled, name="cancelled"),
    path("stripe/webhook/", views.stripe_webhook, name="stripe_webhook"),
]
