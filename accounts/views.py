"""Authentication and account routing views."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render

from accounts.forms import PatientRegistrationForm, RoleLoginForm
from accounts.models import User
from healthcare.models import Patient


def home_view(request):
    """Public landing page introducing the academic overdose risk demonstration."""
    if request.user.is_authenticated:
        return redirect("accounts:role_redirect")
    return render(request, "home.html")


@login_required
def role_redirect_view(request):
    """Redirect authenticated users to their role-specific dashboard."""
    user = request.user
    if user.role == User.Role.ADMIN or user.is_superuser:
        return redirect("healthcare:admin_dashboard")
    if user.role == User.Role.DOCTOR:
        return redirect("healthcare:doctor_dashboard")
    return redirect("healthcare:patient_dashboard")


def patient_register_view(request):
    """Register a new patient account and persist initial medical details."""
    if request.user.is_authenticated:
        return redirect("accounts:role_redirect")

    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save(commit=False)
                user.role = User.Role.PATIENT
                user.email = form.cleaned_data["email"]
                user.phone = form.cleaned_data.get("phone", "")
                user.save()

                Patient.objects.create(
                    user=user,
                    age=form.cleaned_data["age"],
                    weight_kg=form.cleaned_data["weight_kg"],
                    gender=form.cleaned_data["gender"],
                    blood_group=form.cleaned_data.get("blood_group", ""),
                    allergies=form.cleaned_data.get("allergies") or "None reported",
                    liver_disease=form.cleaned_data.get("liver_disease", False),
                    kidney_disease=form.cleaned_data.get("kidney_disease", False),
                    alcohol_use=form.cleaned_data.get("alcohol_use", False),
                    chronic_conditions=form.cleaned_data.get("chronic_conditions") or "None reported",
                    current_medications=form.cleaned_data.get("current_medications") or "None reported",
                    emergency_contact=form.cleaned_data.get("emergency_contact", ""),
                )

            login(request, user)
            messages.success(
                request,
                f"Welcome, {user.display_name}! Your patient account has been created.",
            )
            return redirect("healthcare:patient_dashboard")
    else:
        form = PatientRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def _handle_role_login(request, expected_role: str | None, portal_title: str, template_name: str):
    """Shared secure authentication helper with optional role enforcement."""
    if request.user.is_authenticated:
        return redirect("accounts:role_redirect")

    if request.method == "POST":
        form = RoleLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if expected_role:
                role_ok = (
                    (expected_role == User.Role.ADMIN and (user.role == User.Role.ADMIN or user.is_superuser))
                    or user.role == expected_role
                )
                if not role_ok:
                    messages.error(
                        request,
                        f"This portal is restricted to {expected_role} accounts. Please use the appropriate sign-in portal.",
                    )
                    return render(
                        request,
                        template_name,
                        {"form": form, "portal_title": portal_title, "expected_role": expected_role},
                    )
            login(request, user)
            messages.success(request, f"Signed in as {user.display_name}.")
            next_url = request.POST.get("next") or request.GET.get("next")
            if next_url and next_url.startswith("/"):
                return redirect(next_url)
            return redirect("accounts:role_redirect")
    else:
        form = RoleLoginForm(request)

    return render(
        request,
        template_name,
        {"form": form, "portal_title": portal_title, "expected_role": expected_role},
    )


def patient_login_view(request):
    """General / patient sign-in view."""
    return _handle_role_login(
        request,
        expected_role=None,
        portal_title="Patient & Portal Sign In",
        template_name="accounts/login.html",
    )


def doctor_login_view(request):
    """Dedicated doctor portal sign-in view."""
    return _handle_role_login(
        request,
        expected_role=User.Role.DOCTOR,
        portal_title="Doctor Portal Sign In",
        template_name="accounts/login.html",
    )


def admin_login_view(request):
    """Dedicated administrator portal sign-in view."""
    return _handle_role_login(
        request,
        expected_role=User.Role.ADMIN,
        portal_title="Administrator Portal Sign In",
        template_name="accounts/login.html",
    )


@login_required
def logout_view(request):
    """Log out the current user via POST (or safe redirect)."""
    logout(request)
    messages.info(request, "You have been securely logged out.")
    return redirect("accounts:home")
