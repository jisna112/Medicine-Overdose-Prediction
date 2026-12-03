"""Forms for secure patient registration, role login, and doctor provisioning."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from accounts.models import User


class PatientRegistrationForm(UserCreationForm):
    """Registration form creating a Patient user and initial medical profile."""

    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)

    age = forms.IntegerField(min_value=1, max_value=120, required=True)
    weight_kg = forms.DecimalField(
        min_value=5,
        max_digits=6,
        decimal_places=2,
        required=True,
        label="Weight (kg)",
    )
    gender = forms.ChoiceField(
        choices=[
            ("Female", "Female"),
            ("Male", "Male"),
            ("Other", "Other"),
            ("Prefer not to say", "Prefer not to say"),
        ],
        required=True,
    )
    blood_group = forms.ChoiceField(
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
        ],
        required=False,
    )
    allergies = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "e.g., Penicillin, Sulfa drugs (or None)"}),
        required=False,
    )
    liver_disease = forms.BooleanField(required=False, label="History of liver condition")
    kidney_disease = forms.BooleanField(required=False, label="History of kidney condition")
    alcohol_use = forms.BooleanField(required=False, label="Regular alcohol consumption")
    chronic_conditions = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "e.g., Hypertension, Type 2 Diabetes"}),
        required=False,
    )
    current_medications = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 2, "placeholder": "List current regular medications (if any)"}),
        required=False,
    )
    emergency_contact = forms.CharField(max_length=120, required=False)

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "password1",
            "password2",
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

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean_weight_kg(self):
        weight = self.cleaned_data["weight_kg"]
        if weight < 5 or weight > 350:
            raise ValidationError("Please enter a valid weight between 5 kg and 350 kg.")
        return weight


class RoleLoginForm(AuthenticationForm):
    """Styled login form used across patient, doctor, and admin login views."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update(
            {"class": "form-control form-control-lg", "placeholder": "Enter username"}
        )
        self.fields["password"].widget.attrs.update(
            {"class": "form-control form-control-lg", "placeholder": "Enter password"}
        )


class DoctorAccountCreationForm(UserCreationForm):
    """Admin form to create a new Doctor user and Doctor profile."""

    first_name = forms.CharField(max_length=100, required=True)
    last_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=20, required=False)
    specialization = forms.CharField(max_length=120, required=True)
    license_number = forms.CharField(max_length=60, required=True)
    hospital_affiliation = forms.CharField(max_length=160, required=False)
    years_experience = forms.IntegerField(min_value=0, max_value=70, initial=5)

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "phone",
            "password1",
            "password2",
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email
