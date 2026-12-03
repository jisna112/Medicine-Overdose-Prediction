"""URL patterns for authentication and role portals."""

from django.urls import path
from accounts import views

app_name = "accounts"

urlpatterns = [
    path("", views.home_view, name="home"),
    path("dashboard/", views.role_redirect_view, name="role_redirect"),
    path("register/", views.patient_register_view, name="register"),
    path("login/", views.patient_login_view, name="login"),
    path("doctor/login/", views.doctor_login_view, name="doctor_login"),
    path("admin-portal/login/", views.admin_login_view, name="admin_login"),
    path("logout/", views.logout_view, name="logout"),
]
