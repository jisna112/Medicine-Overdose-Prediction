"""Root URL routing for Medicine Overdose Risk Prediction System."""

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("", include("accounts.urls")),
    path("", include("healthcare.urls")),
]
