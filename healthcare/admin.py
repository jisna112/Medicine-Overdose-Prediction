"""Django admin registration for healthcare domain models."""

from django.contrib import admin
from healthcare.models import Consultation, Doctor, Patient, PredictionRecord


@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ("user", "age", "weight_kg", "gender", "liver_disease", "kidney_disease", "created_at")
    search_fields = ("user__username", "user__first_name", "user__last_name", "user__email")


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ("user", "specialization", "license_number", "hospital_affiliation", "is_verified")
    list_filter = ("is_verified", "specialization")
    search_fields = ("user__username", "user__first_name", "user__last_name", "license_number")


@admin.register(PredictionRecord)
class PredictionRecordAdmin(admin.ModelAdmin):
    list_display = ("patient", "medicine_name", "total_daily_dose_mg", "predicted_risk", "confidence_score", "created_at")
    list_filter = ("predicted_risk", "medicine_name")
    search_fields = ("patient__user__username", "medicine_name")


@admin.register(Consultation)
class ConsultationAdmin(admin.ModelAdmin):
    list_display = ("id", "patient", "doctor", "prediction_record", "status", "reviewed_at")
    list_filter = ("status",)
