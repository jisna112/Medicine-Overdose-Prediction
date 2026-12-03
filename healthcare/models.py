"""
Domain models mapped explicitly to MySQL tables:
- patients
- doctors
- prediction_records
- consultations
"""

from django.conf import settings
from django.db import models


class Patient(models.Model):
    """Patient medical profile linked 1-to-1 with a User account."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="patient_profile",
    )
    age = models.PositiveIntegerField()
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2)
    gender = models.CharField(max_length=20, default="Prefer not to say")
    blood_group = models.CharField(max_length=10, blank=True, default="")
    allergies = models.TextField(blank=True, default="None reported")
    liver_disease = models.BooleanField(default=False)
    kidney_disease = models.BooleanField(default=False)
    alcohol_use = models.BooleanField(default=False)
    chronic_conditions = models.TextField(blank=True, default="None reported")
    current_medications = models.TextField(blank=True, default="None reported")
    emergency_contact = models.CharField(max_length=120, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "patients"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Patient: {self.user.display_name} (Age {self.age})"


class Doctor(models.Model):
    """Doctor profile linked 1-to-1 with a User account."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="doctor_profile",
    )
    specialization = models.CharField(max_length=120)
    license_number = models.CharField(max_length=60, unique=True)
    hospital_affiliation = models.CharField(max_length=160, blank=True, default="")
    years_experience = models.PositiveIntegerField(default=0)
    is_verified = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "doctors"
        ordering = ["user__first_name", "user__last_name"]

    def __str__(self) -> str:
        return f"Dr. {self.user.display_name} ({self.specialization})"


class PredictionRecord(models.Model):
    """Stores each ML prediction run, input snapshot, probabilities, and explanation."""

    class RiskTier(models.TextChoices):
        LOW = "Low", "Low Risk"
        MODERATE = "Moderate", "Moderate Risk"
        HIGH = "High", "High Risk"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="predictions",
    )
    age = models.PositiveIntegerField()
    weight_kg = models.DecimalField(max_digits=6, decimal_places=2)
    medicine_name = models.CharField(max_length=120)
    medicine_category = models.CharField(max_length=80)
    dosage_mg = models.DecimalField(max_digits=10, decimal_places=3)
    frequency_per_day = models.PositiveIntegerField()
    duration_days = models.PositiveIntegerField()
    concurrent_medications_count = models.PositiveIntegerField(default=0)
    liver_impairment = models.BooleanField(default=False)
    kidney_impairment = models.BooleanField(default=False)
    alcohol_use = models.BooleanField(default=False)
    medical_history_notes = models.TextField(blank=True, default="")

    total_daily_dose_mg = models.DecimalField(max_digits=12, decimal_places=3)
    dose_per_kg = models.DecimalField(max_digits=10, decimal_places=4)

    predicted_risk = models.CharField(
        max_length=20,
        choices=RiskTier.choices,
        db_index=True,
    )
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2)
    prob_low = models.DecimalField(max_digits=5, decimal_places=2)
    prob_moderate = models.DecimalField(max_digits=5, decimal_places=2)
    prob_high = models.DecimalField(max_digits=5, decimal_places=2)
    explanation_json = models.JSONField(default=list)
    safety_alert_message = models.TextField()
    model_version = models.CharField(max_length=60, default="1.0.0-academic-synthetic")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "prediction_records"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.patient.user.display_name} - {self.medicine_name} ({self.predicted_risk})"


class Consultation(models.Model):
    """Doctor review and consultation notes attached to a patient prediction record."""

    class Status(models.TextChoices):
        PENDING = "Pending Review", "Pending Review"
        REVIEWED = "Reviewed", "Reviewed"
        FOLLOW_UP = "Follow-up Recommended", "Follow-up Recommended"

    prediction_record = models.ForeignKey(
        PredictionRecord,
        on_delete=models.CASCADE,
        related_name="consultations",
    )
    patient = models.ForeignKey(
        Patient,
        on_delete=models.CASCADE,
        related_name="consultations",
    )
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="consultations",
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    patient_note = models.TextField(blank=True, default="")
    doctor_comments = models.TextField(blank=True, default="")
    recommendation_summary = models.TextField(blank=True, default="")
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "consultations"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Consultation #{self.pk} - {self.status}"
