"""URL patterns for patient, doctor, admin, prediction, and chart endpoints."""

from django.urls import path
from healthcare import views

app_name = "healthcare"

urlpatterns = [
    # Patient module
    path("patient/dashboard/", views.patient_dashboard_view, name="patient_dashboard"),
    path("patient/profile/", views.patient_profile_edit_view, name="patient_profile_edit"),
    path("patient/history/", views.patient_history_view, name="patient_history"),
    path("predict/", views.predict_risk_view, name="predict_risk"),
    path("predictions/<int:pk>/", views.prediction_detail_view, name="prediction_detail"),
    path("predictions/<int:pk>/consult/", views.request_consultation_view, name="request_consultation"),
    # Doctor module
    path("doctor/dashboard/", views.doctor_dashboard_view, name="doctor_dashboard"),
    path("doctor/patients/<int:patient_id>/", views.doctor_patient_detail_view, name="doctor_patient_detail"),
    path("doctor/review/<int:prediction_id>/", views.doctor_review_prediction_view, name="doctor_review_prediction"),
    # Admin module
    path("admin-portal/dashboard/", views.admin_dashboard_view, name="admin_dashboard"),
    path("admin-portal/patients/", views.admin_manage_patients_view, name="admin_manage_patients"),
    path("admin-portal/doctors/", views.admin_manage_doctors_view, name="admin_manage_doctors"),
    path("admin-portal/users/<int:user_id>/toggle/", views.admin_toggle_user_active_view, name="admin_toggle_user"),
    path("admin-portal/doctors/<int:doctor_id>/verify/", views.admin_toggle_doctor_verify_view, name="admin_toggle_doctor_verify"),
    # Model insights & chart APIs
    path("model-insights/", views.model_insights_view, name="model_insights"),
    path("api/patient/charts/", views.api_patient_chart_data, name="api_patient_charts"),
    path("api/admin/charts/", views.api_admin_chart_data, name="api_admin_charts"),
]
