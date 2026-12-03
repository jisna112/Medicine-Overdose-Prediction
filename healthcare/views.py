"""Views for Patient, Doctor, Admin dashboards, ML prediction, and Chart APIs."""

import json

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Count, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from accounts.decorators import admin_required, doctor_required, patient_required
from accounts.forms import DoctorAccountCreationForm
from accounts.models import User
from healthcare.forms import (
    ConsultationRequestForm,
    ConsultationReviewForm,
    PatientProfileForm,
    PredictionInputForm,
)
from healthcare.models import Consultation, Doctor, Patient, PredictionRecord
from ml.medicine_catalog import MEDICINE_CATALOG
from ml.predictor import MEDICAL_DISCLAIMER, load_model_metrics, predict_overdose_risk


def _get_or_create_patient_profile(user: User) -> Patient:
    """Safely fetch or initialize a Patient profile for a patient user."""
    profile, _ = Patient.objects.get_or_create(
        user=user,
        defaults={
            "age": 30,
            "weight_kg": 70.0,
            "gender": "Prefer not to say",
        },
    )
    return profile


# ---------------------------------------------------------------------------
# Patient Module
# ---------------------------------------------------------------------------


@patient_required
def patient_dashboard_view(request):
    """Patient dashboard showing stored profile, risk stats, charts, and history."""
    patient = _get_or_create_patient_profile(request.user)
    predictions = patient.predictions.all()
    consultations = patient.consultations.select_related("doctor__user", "prediction_record").all()

    risk_counts = {
        "Low": predictions.filter(predicted_risk=PredictionRecord.RiskTier.LOW).count(),
        "Moderate": predictions.filter(predicted_risk=PredictionRecord.RiskTier.MODERATE).count(),
        "High": predictions.filter(predicted_risk=PredictionRecord.RiskTier.HIGH).count(),
    }
    latest_prediction = predictions.first()

    context = {
        "patient": patient,
        "predictions": predictions[:10],
        "total_predictions": predictions.count(),
        "risk_counts": risk_counts,
        "latest_prediction": latest_prediction,
        "consultations": consultations[:6],
        "disclaimer": MEDICAL_DISCLAIMER,
    }
    return render(request, "healthcare/patient_dashboard.html", context)


@patient_required
def patient_profile_edit_view(request):
    """Allow patients to update their demographic and medical history profile."""
    patient = _get_or_create_patient_profile(request.user)

    if request.method == "POST":
        form = PatientProfileForm(request.POST, instance=patient, user=request.user)
        if form.is_valid():
            with transaction.atomic():
                request.user.first_name = form.cleaned_data["first_name"]
                request.user.last_name = form.cleaned_data["last_name"]
                request.user.phone = form.cleaned_data.get("phone", "")
                request.user.save(update_fields=["first_name", "last_name", "phone"])
                form.save()
            messages.success(request, "Your patient profile and medical history have been updated.")
            return redirect("healthcare:patient_dashboard")
    else:
        form = PatientProfileForm(instance=patient, user=request.user)

    return render(
        request,
        "healthcare/patient_profile_edit.html",
        {"form": form, "patient": patient},
    )


@patient_required
def predict_risk_view(request):
    """Enter patient & medicine parameters, run ML prediction, and display results."""
    patient = _get_or_create_patient_profile(request.user)
    prediction_record = None
    prediction_result = None

    initial_data = {
        "age": patient.age,
        "weight_kg": patient.weight_kg,
        "liver_impairment": patient.liver_disease,
        "kidney_impairment": patient.kidney_disease,
        "alcohol_use": patient.alcohol_use,
        "medical_history_notes": (
            f"Chronic: {patient.chronic_conditions}; Allergies: {patient.allergies}"
        ).strip(),
    }

    if request.method == "POST":
        form = PredictionInputForm(request.POST)
        if form.is_valid():
            cleaned = form.cleaned_data
            prediction_result = predict_overdose_risk(cleaned)

            prediction_record = PredictionRecord.objects.create(
                patient=patient,
                age=cleaned["age"],
                weight_kg=cleaned["weight_kg"],
                medicine_name=cleaned["medicine_name"],
                medicine_category=prediction_result["medicine_category"],
                dosage_mg=cleaned["dosage_mg"],
                frequency_per_day=cleaned["frequency_per_day"],
                duration_days=cleaned["duration_days"],
                concurrent_medications_count=cleaned["concurrent_medications_count"],
                liver_impairment=cleaned["liver_impairment"],
                kidney_impairment=cleaned["kidney_impairment"],
                alcohol_use=cleaned["alcohol_use"],
                medical_history_notes=cleaned.get("medical_history_notes", ""),
                total_daily_dose_mg=prediction_result["total_daily_dose_mg"],
                dose_per_kg=prediction_result["dose_per_kg"],
                predicted_risk=prediction_result["predicted_risk"],
                confidence_score=prediction_result["confidence_score"],
                prob_low=prediction_result["probabilities"]["Low"],
                prob_moderate=prediction_result["probabilities"]["Moderate"],
                prob_high=prediction_result["probabilities"]["High"],
                explanation_json=prediction_result["explanation_factors"],
                safety_alert_message=prediction_result["safety_alert"]["message"],
                model_version=prediction_result["model_version"],
            )

            # Automatically flag High-risk records with an informational pending consultation option
            if request.headers.get("X-Requested-With") == "XMLHttpRequest":
                return JsonResponse(
                    {
                        "success": True,
                        "record_id": prediction_record.id,
                        "result": prediction_result,
                        "detail_url": f"/predictions/{prediction_record.id}/",
                    }
                )

            messages.info(
                request,
                f"Academic prediction completed: {prediction_record.predicted_risk} Risk Tier.",
            )
            return redirect("healthcare:prediction_detail", pk=prediction_record.id)

        if request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return JsonResponse({"success": False, "errors": form.errors}, status=400)
    else:
        form = PredictionInputForm(initial=initial_data)

    catalog_json = json.dumps(
        {
            name: {
                "category": meta["category"],
                "typical_single_mg": meta["typical_single_mg"],
            }
            for name, meta in MEDICINE_CATALOG.items()
        }
    )

    return render(
        request,
        "healthcare/predict_risk.html",
        {
            "form": form,
            "patient": patient,
            "catalog_json": catalog_json,
            "disclaimer": MEDICAL_DISCLAIMER,
            "prediction_record": prediction_record,
            "prediction_result": prediction_result,
        },
    )


@login_required
def prediction_detail_view(request, pk: int):
    """View full prediction results, explanation, risk alert, and consultations."""
    record = get_object_or_404(
        PredictionRecord.objects.select_related("patient__user"),
        pk=pk,
    )

    # Authorization: patient owns record, or doctor/admin can inspect
    if request.user.is_patient():
        if record.patient.user_id != request.user.id:
            messages.error(request, "You can only view your own prediction records.")
            return redirect("healthcare:patient_dashboard")
    elif not (request.user.is_doctor() or request.user.is_admin_role()):
        return redirect("accounts:role_redirect")

    consultations = record.consultations.select_related("doctor__user").all()
    consultation_form = ConsultationRequestForm()

    if record.predicted_risk == PredictionRecord.RiskTier.HIGH:
        alert_level = "danger"
        alert_headline = "High Academic Risk Alert — Contact a Qualified Healthcare Professional"
    elif record.predicted_risk == PredictionRecord.RiskTier.MODERATE:
        alert_level = "warning"
        alert_headline = "Moderate Academic Risk Notice — Consult a Healthcare Professional"
    else:
        alert_level = "success"
        alert_headline = "Low Academic Risk Tier — Informational Demonstration Only"

    return render(
        request,
        "healthcare/prediction_detail.html",
        {
            "record": record,
            "consultations": consultations,
            "consultation_form": consultation_form,
            "alert_level": alert_level,
            "alert_headline": alert_headline,
            "disclaimer": MEDICAL_DISCLAIMER,
        },
    )


@patient_required
@require_POST
def request_consultation_view(request, pk: int):
    """Patient requests a doctor review for one of their prediction records."""
    patient = _get_or_create_patient_profile(request.user)
    record = get_object_or_404(PredictionRecord, pk=pk, patient=patient)
    form = ConsultationRequestForm(request.POST)

    if form.is_valid():
        Consultation.objects.create(
            prediction_record=record,
            patient=patient,
            doctor=form.cleaned_data.get("doctor"),
            patient_note=form.cleaned_data.get("patient_note", ""),
            status=Consultation.Status.PENDING,
        )
        messages.success(
            request,
            "Consultation request submitted. A doctor can now review your prediction record.",
        )
    else:
        messages.error(request, "Unable to submit consultation request. Please check your input.")

    return redirect("healthcare:prediction_detail", pk=record.id)


@patient_required
def patient_history_view(request):
    """Full searchable prediction history for the logged-in patient."""
    patient = _get_or_create_patient_profile(request.user)
    risk_filter = request.GET.get("risk", "").strip()
    qs = patient.predictions.all()
    if risk_filter in ("Low", "Moderate", "High"):
        qs = qs.filter(predicted_risk=risk_filter)

    return render(
        request,
        "healthcare/patient_history.html",
        {
            "patient": patient,
            "predictions": qs,
            "risk_filter": risk_filter,
        },
    )


# ---------------------------------------------------------------------------
# Doctor Module
# ---------------------------------------------------------------------------


@doctor_required
def doctor_dashboard_view(request):
    """Doctor dashboard showing pending reviews, patient list, and prediction queue."""
    doctor = Doctor.objects.filter(user=request.user).first()
    risk_filter = request.GET.get("risk", "").strip()
    search_query = request.GET.get("q", "").strip()

    consultations_qs = Consultation.objects.select_related(
        "patient__user", "prediction_record", "doctor__user"
    ).filter(
        Q(doctor__isnull=True) | Q(doctor=doctor)
    )
    pending_consultations = consultations_qs.filter(status=Consultation.Status.PENDING)

    recent_predictions = PredictionRecord.objects.select_related("patient__user").all()
    if risk_filter in ("Low", "Moderate", "High"):
        recent_predictions = recent_predictions.filter(predicted_risk=risk_filter)
    if search_query:
        recent_predictions = recent_predictions.filter(
            Q(patient__user__first_name__icontains=search_query)
            | Q(patient__user__last_name__icontains=search_query)
            | Q(patient__user__username__icontains=search_query)
            | Q(medicine_name__icontains=search_query)
        )

    patients = Patient.objects.select_related("user").annotate(
        prediction_count=Count("predictions")
    )

    context = {
        "doctor": doctor,
        "pending_consultations": pending_consultations[:10],
        "all_consultations": consultations_qs[:12],
        "recent_predictions": recent_predictions[:20],
        "patients": patients[:15],
        "risk_filter": risk_filter,
        "search_query": search_query,
        "stats": {
            "total_patients": Patient.objects.count(),
            "pending_reviews": pending_consultations.count(),
            "high_risk_records": PredictionRecord.objects.filter(
                predicted_risk=PredictionRecord.RiskTier.HIGH
            ).count(),
            "reviewed_by_me": (
                Consultation.objects.filter(doctor=doctor)
                .exclude(status=Consultation.Status.PENDING)
                .count()
                if doctor
                else 0
            ),
        },
    }
    return render(request, "healthcare/doctor_dashboard.html", context)


@doctor_required
def doctor_patient_detail_view(request, patient_id: int):
    """Doctor view of a patient's profile, history, predictions, and consultations."""
    patient = get_object_or_404(Patient.objects.select_related("user"), pk=patient_id)
    predictions = patient.predictions.all()
    consultations = patient.consultations.select_related("doctor__user", "prediction_record").all()

    return render(
        request,
        "healthcare/doctor_patient_detail.html",
        {
            "patient": patient,
            "predictions": predictions,
            "consultations": consultations,
            "disclaimer": MEDICAL_DISCLAIMER,
        },
    )


@doctor_required
def doctor_review_prediction_view(request, prediction_id: int):
    """Doctor reviews a specific prediction record and submits comments/recommendations."""
    doctor = Doctor.objects.filter(user=request.user).first()
    if doctor is None:
        messages.error(request, "Doctor profile is not configured for this user.")
        return redirect("accounts:role_redirect")

    record = get_object_or_404(
        PredictionRecord.objects.select_related("patient__user"),
        pk=prediction_id,
    )

    # Check if there is an existing pending consultation for this prediction or create/update one
    consultation = (
        Consultation.objects.filter(prediction_record=record)
        .filter(Q(doctor=doctor) | Q(doctor__isnull=True))
        .order_by("-created_at")
        .first()
    )

    if request.method == "POST":
        form = ConsultationReviewForm(request.POST, instance=consultation)
        if form.is_valid():
            saved = form.save(commit=False)
            saved.prediction_record = record
            saved.patient = record.patient
            saved.doctor = doctor
            saved.reviewed_at = timezone.now()
            saved.save()
            messages.success(
                request,
                f"Review saved for {record.patient.user.display_name} ({record.medicine_name}).",
            )
            return redirect("healthcare:doctor_dashboard")
    else:
        initial = {}
        if consultation is None:
            initial = {"status": Consultation.Status.REVIEWED}
        form = ConsultationReviewForm(instance=consultation, initial=initial)

    return render(
        request,
        "healthcare/doctor_review.html",
        {
            "record": record,
            "consultation": consultation,
            "form": form,
            "disclaimer": MEDICAL_DISCLAIMER,
        },
    )


# ---------------------------------------------------------------------------
# Admin Module
# ---------------------------------------------------------------------------


@admin_required
def admin_dashboard_view(request):
    """Admin overview with system statistics, charts, and ML model metrics."""
    total_users = User.objects.count()
    total_patients = Patient.objects.count()
    total_doctors = Doctor.objects.count()
    total_predictions = PredictionRecord.objects.count()
    total_consultations = Consultation.objects.count()
    pending_consultations = Consultation.objects.filter(status=Consultation.Status.PENDING).count()

    risk_breakdown = {
        "Low": PredictionRecord.objects.filter(predicted_risk=PredictionRecord.RiskTier.LOW).count(),
        "Moderate": PredictionRecord.objects.filter(predicted_risk=PredictionRecord.RiskTier.MODERATE).count(),
        "High": PredictionRecord.objects.filter(predicted_risk=PredictionRecord.RiskTier.HIGH).count(),
    }

    recent_predictions = PredictionRecord.objects.select_related("patient__user")[:8]
    ml_metrics = load_model_metrics()

    return render(
        request,
        "healthcare/admin_dashboard.html",
        {
            "stats": {
                "total_users": total_users,
                "total_patients": total_patients,
                "total_doctors": total_doctors,
                "total_predictions": total_predictions,
                "total_consultations": total_consultations,
                "pending_consultations": pending_consultations,
                "high_risk_count": risk_breakdown["High"],
            },
            "risk_breakdown": risk_breakdown,
            "recent_predictions": recent_predictions,
            "ml_metrics": ml_metrics,
        },
    )


@admin_required
def admin_manage_patients_view(request):
    """Admin view to list, search, and toggle activation of patient accounts."""
    query = request.GET.get("q", "").strip()
    patients = Patient.objects.select_related("user").annotate(
        prediction_count=Count("predictions")
    )
    if query:
        patients = patients.filter(
            Q(user__username__icontains=query)
            | Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(user__email__icontains=query)
        )

    return render(
        request,
        "healthcare/admin_patients.html",
        {"patients": patients, "query": query},
    )


@admin_required
@require_POST
def admin_toggle_user_active_view(request, user_id: int):
    """Activate or deactivate a patient/doctor account."""
    target_user = get_object_or_404(User, pk=user_id)
    if target_user.id == request.user.id:
        messages.error(request, "You cannot deactivate your own active administrator account.")
        return redirect("healthcare:admin_dashboard")

    target_user.is_active = not target_user.is_active
    target_user.save(update_fields=["is_active"])
    state = "activated" if target_user.is_active else "deactivated"
    messages.success(request, f"Account '{target_user.username}' has been {state}.")

    if target_user.is_doctor():
        return redirect("healthcare:admin_manage_doctors")
    return redirect("healthcare:admin_manage_patients")


@admin_required
def admin_manage_doctors_view(request):
    """Admin view to list doctors, verify profiles, and create new doctor accounts."""
    if request.method == "POST":
        form = DoctorAccountCreationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save(commit=False)
                user.role = User.Role.DOCTOR
                user.email = form.cleaned_data["email"]
                user.phone = form.cleaned_data.get("phone", "")
                user.save()

                Doctor.objects.create(
                    user=user,
                    specialization=form.cleaned_data["specialization"],
                    license_number=form.cleaned_data["license_number"],
                    hospital_affiliation=form.cleaned_data.get("hospital_affiliation", ""),
                    years_experience=form.cleaned_data.get("years_experience", 0),
                    is_verified=True,
                )
            messages.success(request, f"Doctor account for Dr. {user.display_name} created.")
            return redirect("healthcare:admin_manage_doctors")
    else:
        form = DoctorAccountCreationForm()

    doctors = Doctor.objects.select_related("user").annotate(
        consultation_count=Count("consultations")
    )
    return render(
        request,
        "healthcare/admin_doctors.html",
        {"doctors": doctors, "form": form},
    )


@admin_required
@require_POST
def admin_toggle_doctor_verify_view(request, doctor_id: int):
    """Toggle verification status of a doctor profile."""
    doctor = get_object_or_404(Doctor.objects.select_related("user"), pk=doctor_id)
    doctor.is_verified = not doctor.is_verified
    doctor.save(update_fields=["is_verified"])
    status_label = "verified" if doctor.is_verified else "marked unverified"
    messages.success(request, f"Dr. {doctor.user.display_name} has been {status_label}.")
    return redirect("healthcare:admin_manage_doctors")


# ---------------------------------------------------------------------------
# ML Model Insights & Chart JSON APIs
# ---------------------------------------------------------------------------


@login_required
def model_insights_view(request):
    """Display synthetic dataset overview, model comparison, and feature importances."""
    metrics = load_model_metrics()
    return render(
        request,
        "healthcare/model_insights.html",
        {
            "metrics": metrics,
            "disclaimer": MEDICAL_DISCLAIMER,
        },
    )


@patient_required
def api_patient_chart_data(request):
    """JSON data for Chart.js on the Patient Dashboard."""
    patient = _get_or_create_patient_profile(request.user)
    records = list(patient.predictions.order_by("created_at")[:12])

    risk_counts = {
        "Low": patient.predictions.filter(predicted_risk=PredictionRecord.RiskTier.LOW).count(),
        "Moderate": patient.predictions.filter(predicted_risk=PredictionRecord.RiskTier.MODERATE).count(),
        "High": patient.predictions.filter(predicted_risk=PredictionRecord.RiskTier.HIGH).count(),
    }

    timeline = [
        {
            "label": f"{r.medicine_name} ({r.created_at.strftime('%b %d')})",
            "prob_low": float(r.prob_low),
            "prob_moderate": float(r.prob_moderate),
            "prob_high": float(r.prob_high),
            "risk": r.predicted_risk,
        }
        for r in records
    ]

    return JsonResponse({"risk_counts": risk_counts, "timeline": timeline})


@admin_required
def api_admin_chart_data(request):
    """JSON data for Chart.js on the Admin Dashboard."""
    risk_counts = {
        "Low": PredictionRecord.objects.filter(predicted_risk=PredictionRecord.RiskTier.LOW).count(),
        "Moderate": PredictionRecord.objects.filter(predicted_risk=PredictionRecord.RiskTier.MODERATE).count(),
        "High": PredictionRecord.objects.filter(predicted_risk=PredictionRecord.RiskTier.HIGH).count(),
    }

    med_rows = (
        PredictionRecord.objects.values("medicine_name")
        .annotate(total=Count("id"))
        .order_by("-total")[:8]
    )

    return JsonResponse(
        {
            "risk_counts": risk_counts,
            "top_medicines": list(med_rows),
        }
    )
