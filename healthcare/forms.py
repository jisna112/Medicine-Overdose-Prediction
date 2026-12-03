"""Validated forms for patient profiles, ML risk prediction inputs, and doctor reviews."""

from django import forms
from django.core.exceptions import ValidationError

from healthcare.models import Consultation, Doctor, Patient
from ml.medicine_catalog import MEDICINE_CATALOG, get_medicine_choices


class PatientProfileForm(forms.ModelForm):
    """Form allowing patients to update their stored demographic and medical history."""

    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    phone = forms.CharField(max_length=20, required=False)

    class Meta:
        model = Patient
        fields = [
            "age",
            "weight_kg",
            "gender",
            "blood_group",
            "allergies",
            "liver_disease",
            "kidney_disease",
            "alcohol_use",
            "chronic_conditions",
            "current_medications",
            "emergency_contact",
        ]
        widgets = {
            "allergies": forms.Textarea(attrs={"rows": 2}),
            "chronic_conditions": forms.Textarea(attrs={"rows": 2}),
            "current_medications": forms.Textarea(attrs={"rows": 2}),
            "gender": forms.Select(
                choices=[
                    ("Female", "Female"),
                    ("Male", "Male"),
                    ("Other", "Other"),
                    ("Prefer not to say", "Prefer not to say"),
                ]
            ),
            "blood_group": forms.Select(
                choices=[
                    ("", "Select (Optional)"),
                    ("A+", "A+"),
                    ("A-", "A-"),
                    ("B+", "B+"),
                    ("B-", "B-"),
                    ("AB+", "AB+"),
                    ("AB-", "AB-"),
                    ("O+", "O+"),
                    ("O-", "O-"),
                ]
            ),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields["first_name"].initial = user.first_name
            self.fields["last_name"].initial = user.last_name
            self.fields["phone"].initial = user.phone

        for field in self.fields.values():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({"class": "form-check-input"})
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})


class PredictionInputForm(forms.Form):
    """Validated input form for running the academic ML overdose risk predictor."""

    age = forms.IntegerField(min_value=1, max_value=120, label="Patient Age (years)")
    weight_kg = forms.DecimalField(
        min_value=5,
        max_value=350,
        max_digits=6,
        decimal_places=2,
        label="Body Weight (kg)",
    )
    medicine_name = forms.ChoiceField(
        choices=get_medicine_choices(),
        label="Medicine Name",
    )
    dosage_mg = forms.DecimalField(
        min_value=0.01,
        max_value=50000,
        max_digits=10,
        decimal_places=3,
        label="Single Dose Amount (mg)",
    )
    frequency_per_day = forms.IntegerField(
        min_value=1,
        max_value=12,
        initial=2,
        label="Doses per Day",
    )
    duration_days = forms.IntegerField(
        min_value=1,
        max_value=365,
        initial=7,
        label="Course Duration (days)",
    )
    concurrent_medications_count = forms.IntegerField(
        min_value=0,
        max_value=25,
        initial=0,
        label="Number of Concurrent Medications",
    )
    liver_impairment = forms.BooleanField(required=False, label="Liver Impairment / Hepatic History")
    kidney_impairment = forms.BooleanField(required=False, label="Kidney Impairment / Renal History")
    alcohol_use = forms.BooleanField(required=False, label="Regular Alcohol Consumption")
    medical_history_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 2,
                "placeholder": "Optional relevant medical history, allergies, or symptom notes",
            }
        ),
        label="Relevant Medical History Notes",
    )
    acknowledge_disclaimer = forms.BooleanField(
        required=True,
        label=(
            "I understand this is an academic ML demonstration trained on synthetic data, "
            "not a medical diagnostic tool, and I will not start, stop, or alter any medication based on it."
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if isinstance(field.widget, forms.CheckboxInput):
                field.widget.attrs.update({"class": "form-check-input"})
            elif isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})

    def clean_medicine_name(self):
        med = self.cleaned_data["medicine_name"]
        if med not in MEDICINE_CATALOG:
            raise ValidationError("Selected medicine is not in the academic reference catalog.")
        return med


class ConsultationRequestForm(forms.Form):
    """Allows a patient to request a doctor review on a prediction record."""

    doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.filter(is_verified=True, user__is_active=True),
        required=False,
        empty_label="Any Available Verified Doctor",
        label="Preferred Doctor (Optional)",
    )
    patient_note = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "placeholder": "Describe any questions you would like a doctor to review...",
            }
        ),
        label="Note for Doctor",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["doctor"].widget.attrs.update({"class": "form-select"})
        self.fields["patient_note"].widget.attrs.update({"class": "form-control"})


class ConsultationReviewForm(forms.ModelForm):
    """Form for doctors to record review comments and recommendations."""

    class Meta:
        model = Consultation
        fields = ["status", "doctor_comments", "recommendation_summary"]
        widgets = {
            "status": forms.Select(),
            "doctor_comments": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Enter professional observations and risk review notes...",
                }
            ),
            "recommendation_summary": forms.Textarea(
                attrs={
                    "rows": 3,
                    "placeholder": "Recommend follow-up steps or direct in-person clinical evaluation...",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            if isinstance(field.widget, forms.Select):
                field.widget.attrs.update({"class": "form-select"})
            else:
                field.widget.attrs.update({"class": "form-control"})

    def clean_doctor_comments(self):
        comments = self.cleaned_data.get("doctor_comments", "").strip()
        if not comments:
            raise ValidationError("Please provide review comments before saving.")
        return comments
