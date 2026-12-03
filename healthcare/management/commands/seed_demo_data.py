"""
Management command to seed sample users, patients, doctors, ML prediction records,
and doctor consultations for academic demonstration.
"""

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from healthcare.models import Consultation, Doctor, Patient, PredictionRecord
from ml.predictor import predict_overdose_risk


class Command(BaseCommand):
    help = "Seed sample academic demonstration accounts, predictions, and consultations."

    @transaction.atomic
    def handle(self, *args, **options):
        # 1. Admin account
        admin_user, created = User.objects.get_or_create(
            username="admin_demo",
            defaults={
                "email": "admin@medguard.edu",
                "first_name": "System",
                "last_name": "Administrator",
                "role": User.Role.ADMIN,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if created:
            admin_user.set_password("AdminDemo@2026")
            admin_user.save()

        # 2. Doctor accounts
        dr_sharma_user, created = User.objects.get_or_create(
            username="dr_sharma",
            defaults={
                "email": "sharma@medguard.edu",
                "first_name": "Ananya",
                "last_name": "Sharma",
                "role": User.Role.DOCTOR,
                "phone": "+1-555-0102",
            },
        )
        if created:
            dr_sharma_user.set_password("DoctorDemo@2026")
            dr_sharma_user.save()

        dr_sharma, _ = Doctor.objects.get_or_create(
            user=dr_sharma_user,
            defaults={
                "specialization": "Clinical Pharmacology (Demo)",
                "license_number": "ACAD-MD-1042",
                "hospital_affiliation": "University Teaching Hospital",
                "years_experience": 11,
                "is_verified": True,
            },
        )

        dr_patel_user, created = User.objects.get_or_create(
            username="dr_patel",
            defaults={
                "email": "patel@medguard.edu",
                "first_name": "Rohan",
                "last_name": "Patel",
                "role": User.Role.DOCTOR,
                "phone": "+1-555-0103",
            },
        )
        if created:
            dr_patel_user.set_password("DoctorDemo@2026")
            dr_patel_user.save()

        Doctor.objects.get_or_create(
            user=dr_patel_user,
            defaults={
                "specialization": "Internal Medicine (Demo)",
                "license_number": "ACAD-MD-2088",
                "hospital_affiliation": "Metro Health Institute",
                "years_experience": 8,
                "is_verified": True,
            },
        )

        # 3. Patient accounts
        alice_user, created = User.objects.get_or_create(
            username="patient_alice",
            defaults={
                "email": "alice@example.edu",
                "first_name": "Alice",
                "last_name": "Johnson",
                "role": User.Role.PATIENT,
                "phone": "+1-555-0191",
            },
        )
        if created:
            alice_user.set_password("PatientDemo@2026")
            alice_user.save()

        alice, _ = Patient.objects.get_or_create(
            user=alice_user,
            defaults={
                "age": 34,
                "weight_kg": 64.5,
                "gender": "Female",
                "blood_group": "O+",
                "allergies": "Penicillin",
                "liver_disease": False,
                "kidney_disease": False,
                "alcohol_use": False,
                "chronic_conditions": "Mild seasonal migraines",
                "current_medications": "None",
                "emergency_contact": "Mark Johnson (+1-555-0199)",
            },
        )

        bob_user, created = User.objects.get_or_create(
            username="patient_bob",
            defaults={
                "email": "bob@example.edu",
                "first_name": "Robert",
                "last_name": "Miller",
                "role": User.Role.PATIENT,
                "phone": "+1-555-0192",
            },
        )
        if created:
            bob_user.set_password("PatientDemo@2026")
            bob_user.save()

        bob, _ = Patient.objects.get_or_create(
            user=bob_user,
            defaults={
                "age": 68,
                "weight_kg": 62.0,
                "gender": "Male",
                "blood_group": "A+",
                "allergies": "None reported",
                "liver_disease": True,
                "kidney_disease": False,
                "alcohol_use": True,
                "chronic_conditions": "Hypertension, Osteoarthritis",
                "current_medications": "Lisinopril 10mg, Atorvastatin 20mg",
                "emergency_contact": "Sarah Miller (+1-555-0198)",
            },
        )

        # 4. Seed sample prediction records only if none exist
        if PredictionRecord.objects.count() == 0:
            samples = [
                (
                    alice,
                    {
                        "age": 34,
                        "weight_kg": 64.5,
                        "medicine_name": "Acetaminophen",
                        "dosage_mg": 500.0,
                        "frequency_per_day": 2,
                        "duration_days": 5,
                        "concurrent_medications_count": 0,
                        "liver_impairment": False,
                        "kidney_impairment": False,
                        "alcohol_use": False,
                        "medical_history_notes": "Academic sample: standard baseline check.",
                    },
                ),
                (
                    alice,
                    {
                        "age": 34,
                        "weight_kg": 64.5,
                        "medicine_name": "Ibuprofen",
                        "dosage_mg": 800.0,
                        "frequency_per_day": 4,
                        "duration_days": 14,
                        "concurrent_medications_count": 2,
                        "liver_impairment": False,
                        "kidney_impairment": False,
                        "alcohol_use": True,
                        "medical_history_notes": "Academic sample: elevated NSAID frequency check.",
                    },
                ),
                (
                    bob,
                    {
                        "age": 68,
                        "weight_kg": 62.0,
                        "medicine_name": "Acetaminophen",
                        "dosage_mg": 1000.0,
                        "frequency_per_day": 5,
                        "duration_days": 10,
                        "concurrent_medications_count": 4,
                        "liver_impairment": True,
                        "kidney_impairment": False,
                        "alcohol_use": True,
                        "medical_history_notes": "Academic sample: elderly patient with hepatic & alcohol risk factors.",
                    },
                ),
            ]

            created_records = []
            for patient_obj, payload in samples:
                result = predict_overdose_risk(payload)
                rec = PredictionRecord.objects.create(
                    patient=patient_obj,
                    age=payload["age"],
                    weight_kg=payload["weight_kg"],
                    medicine_name=payload["medicine_name"],
                    medicine_category=result["medicine_category"],
                    dosage_mg=payload["dosage_mg"],
                    frequency_per_day=payload["frequency_per_day"],
                    duration_days=payload["duration_days"],
                    concurrent_medications_count=payload["concurrent_medications_count"],
                    liver_impairment=payload["liver_impairment"],
                    kidney_impairment=payload["kidney_impairment"],
                    alcohol_use=payload["alcohol_use"],
                    medical_history_notes=payload["medical_history_notes"],
                    total_daily_dose_mg=result["total_daily_dose_mg"],
                    dose_per_kg=result["dose_per_kg"],
                    predicted_risk=result["predicted_risk"],
                    confidence_score=result["confidence_score"],
                    prob_low=result["probabilities"]["Low"],
                    prob_moderate=result["probabilities"]["Moderate"],
                    prob_high=result["probabilities"]["High"],
                    explanation_json=result["explanation_factors"],
                    safety_alert_message=result["safety_alert"]["message"],
                    model_version=result["model_version"],
                )
                created_records.append(rec)

            # Seed one reviewed consultation and one pending consultation
            Consultation.objects.create(
                prediction_record=created_records[1],
                patient=alice,
                doctor=dr_sharma,
                status=Consultation.Status.REVIEWED,
                patient_note="Checking whether this sample schedule triggers a moderate/high academic alert.",
                doctor_comments=(
                    "Academic review: Elevated total daily intake combined with alcohol flag increased the ML score."
                ),
                recommendation_summary=(
                    "Please consult a licensed physician or pharmacist in person before taking any pain reliever regimen."
                ),
                reviewed_at=timezone.now(),
            )

            Consultation.objects.create(
                prediction_record=created_records[2],
                patient=bob,
                doctor=dr_sharma,
                status=Consultation.Status.PENDING,
                patient_note="High risk alert shown; requesting doctor review for academic demonstration.",
            )

        self.stdout.write(self.style.SUCCESS("Successfully seeded academic demonstration data."))
        self.stdout.write("Demo Credentials:")
        self.stdout.write("  Admin:   admin_demo / AdminDemo@2026")
        self.stdout.write("  Doctor:  dr_sharma  / DoctorDemo@2026")
        self.stdout.write("  Patient: patient_alice / PatientDemo@2026")
        self.stdout.write("  Patient: patient_bob   / PatientDemo@2026")
