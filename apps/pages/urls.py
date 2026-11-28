from django.urls import path

from . import views

app_name = "pages"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("subscribe/", views.subscribe, name="subscribe"),
    path("p/<slug:slug>/", views.page, name="page"),
]
