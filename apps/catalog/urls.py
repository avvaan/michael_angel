from django.urls import path

from . import views

app_name = "catalog"

urlpatterns = [
    path("catalog/", views.product_list, name="list"),
    path("catalog/<slug:slug>/", views.product_list, name="category"),
    path("product/<slug:slug>/", views.product_detail, name="product"),
]
