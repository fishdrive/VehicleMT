"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path

from Vehicle import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("accounts/signup/", views.signup, name="signup"),
    path("", views.vehicle_list, name="vehicle_list"),
    path("vehicles/add/", views.vehicle_create, name="vehicle_create"),
    path("vehicles/<int:pk>/", views.vehicle_detail, name="vehicle_detail"),
    path("vehicles/<int:pk>/edit/", views.vehicle_edit, name="vehicle_edit"),
    path("vehicles/<int:pk>/delete/", views.vehicle_delete, name="vehicle_delete"),
    path(
        "vehicles/<int:pk>/service/add/",
        views.service_create,
        name="service_create",
    ),
    path("vehicles/<int:pk>/fuel/add/", views.fuel_create, name="fuel_create"),
    path("fuel/<int:pk>/delete/", views.fuel_delete, name="fuel_delete"),
    path("service/<int:pk>/edit/", views.service_edit, name="service_edit"),
    path("service/<int:pk>/delete/", views.service_delete, name="service_delete"),
    path(
        "vehicles/<int:pk>/modifications/add/",
        views.modification_create,
        name="modification_create",
    ),
    path(
        "modifications/<int:pk>/edit/",
        views.modification_edit,
        name="modification_edit",
    ),
    path(
        "modifications/<int:pk>/delete/",
        views.modification_delete,
        name="modification_delete",
    ),
]

