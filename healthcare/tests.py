"""Automated tests for ML inference, authentication, RBAC, and healthcare workflows."""

from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from healthcare.models import Consultation, Doctor, Patient, PredictionRecord
from ml.predictor import MEDICAL_DISCLAIMER, predict_overdose_risk


class MLPredictorTests(TestCase):
    """Verify ML inference, probabilities, explanations, and safety disclaimers."""

    def test_low_risk_prediction_structure(self):
        result = predict_overdose_risk(
            {
                "age": 30,
                "weight_kg": 72.0,
                "medicine_name": "Acetaminophen",
                "dosage_mg": 500.0,
                "frequency_per_day": 2,
                "duration_days": 5,
                "concurrent_medications_count": 0,
                "liver_impairment": False,
                "kidney_impairment": False,
                "alcohol_use": False,
            }
        )
        self.assertEqual(result["predicted_risk"], "Low")
        self.assertAlmostEqual(
            result["probabilities"]["Low"]
            + result["probabilities"]["Moderate"]
            + result["probabilities"]["High"],
            100.0,
            delta=0.2,
        )
        self.assertEqual(result["disclaimer"], MEDICAL_DISCLAIMER)
        self.assertTrue(len(result["explanation_factors"]) >= 2)

    def test_high_risk_prediction_triggers_high_tier_and_alert(self):
        result = predict_overdose_risk(
            {
                "age": 72,
                "weight_kg": 54.0,
                "medicine_name": "Morphine",
                "dosage_mg": 45.0,
                "frequency_per_day": 5,
                "duration_days": 21,
                "concurrent_medications_count": 5,
                "liver_impairment": True,
                "kidney_impairment": True,
                "alcohol_use": True,
            }
        )
        self.assertEqual(result["predicted_risk"], "High")
        self.assertEqual(result["safety_alert"]["level"], "danger")
        self.assertIn("qualified healthcare professional", result["safety_alert"]["message"])


class HealthcareWorkflowTests(TestCase):
    """End-to-end Django tests for registration, RBAC, prediction, doctor review, and admin."""

    def setUp(self):
        self.client = Client()

        self.admin_user = User.objects.create_user(
            username="admin_test",
            email="admin_test@medguard.edu",
            password="StrongPass@123",
            role=User.Role.ADMIN,
            is_staff=True,
        )

        self.doctor_user = User.objects.create_user(
            username="doc_test",
            email="doc_test@medguard.edu",
            password="StrongPass@123",
            first_name="Maya",
            last_name="Lin",
            role=User.Role.DOCTOR,
        )
        self.doctor = Doctor.objects.create(
            user=self.doctor_user,
            specialization="Pharmacology",
            license_number="TEST-LIC-001",
            hospital_affiliation="Test Hospital",
            years_experience=6,
            is_verified=True,
        )

        self.patient_user = User.objects.create_user(
            username="pat_test",
            email="pat_test@medguard.edu",
            password="StrongPass@123",
            first_name="Liam",
            last_name="Clark",
            role=User.Role.PATIENT,
        )
        self.patient = Patient.objects.create(
            user=self.patient_user,
            age=40,
            weight_kg=75.0,
            gender="Male",
        )

    def test_patient_registration_creates_user_and_profile(self):
        response = self.client.post(
            reverse("accounts:register"),
            data={
                "username": "new_patient",
                "first_name": "Nora",
                "last_name": "Vance",
                "email": "nora@example.com",
                "phone": "555-0144",
                "password1": "SecureHealth@2026",
                "password2": "SecureHealth@2026",
                "age": 29,
                "weight_kg": "61.5",
                "gender": "Female",
                "blood_group": "A+",
                "allergies": "None",
                "chronic_conditions": "None",
                "current_medications": "None",
                "emergency_contact": "Sam Vance",
            },
        )
        self.assertRedirects(response, reverse("healthcare:patient_dashboard"))
        created_user = User.objects.get(username="new_patient")
        self.assertEqual(created_user.role, User.Role.PATIENT)
        self.assertTrue(Patient.objects.filter(user=created_user, age=29).exists())

    def test_role_based_access_control(self):
        self.client.force_login(self.patient_user)
        resp_doc = self.client.get(reverse("healthcare:doctor_dashboard"))
        resp_admin = self.client.get(reverse("healthcare:admin_dashboard"))
        self.assertEqual(resp_doc.status_code, 302)
        self.assertEqual(resp_admin.status_code, 302)

        self.client.force_login(self.doctor_user)
        self.assertEqual(self.client.get(reverse("healthcare:doctor_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:admin_dashboard")).status_code, 302)

    def test_patient_prediction_and_doctor_review_workflow(self):
        self.client.force_login(self.patient_user)
        resp = self.client.post(
            reverse("healthcare:predict_risk"),
            data={
                "age": 67,
                "weight_kg": "58.0",
                "medicine_name": "Acetaminophen",
                "dosage_mg": "1000",
                "frequency_per_day": 5,
                "duration_days": 14,
                "concurrent_medications_count": 4,
                "liver_impairment": "on",
                "alcohol_use": "on",
                "medical_history_notes": "Academic test case",
                "acknowledge_disclaimer": "on",
            },
        )
        self.assertEqual(resp.status_code, 302)
        record = PredictionRecord.objects.get(patient=self.patient)
        self.assertEqual(record.predicted_risk, "High")
        self.assertEqual(
            self.client.get(reverse("healthcare:prediction_detail", args=[record.id])).status_code,
            200,
        )

        # Patient requests doctor consultation
        consult_resp = self.client.post(
            reverse("healthcare:request_consultation", args=[record.id]),
            data={"doctor": self.doctor.id, "patient_note": "Please review."},
        )
        self.assertEqual(consult_resp.status_code, 302)
        self.assertEqual(Consultation.objects.filter(prediction_record=record).count(), 1)

        # Doctor logs in and submits review comments
        self.client.force_login(self.doctor_user)
        self.assertEqual(
            self.client.get(reverse("healthcare:doctor_review_prediction", args=[record.id])).status_code,
            200,
        )
        review_resp = self.client.post(
            reverse("healthcare:doctor_review_prediction", args=[record.id]),
            data={
                "status": Consultation.Status.FOLLOW_UP,
                "doctor_comments": "High modeled risk; advised direct clinical evaluation.",
                "recommendation_summary": "Consult physician in person before continuing.",
            },
        )
        self.assertRedirects(review_resp, reverse("healthcare:doctor_dashboard"))
        consultation = Consultation.objects.get(prediction_record=record)
        self.assertEqual(consultation.status, Consultation.Status.FOLLOW_UP)
        self.assertIsNotNone(consultation.reviewed_at)

    def test_admin_dashboard_and_chart_apis(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(reverse("healthcare:admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:admin_manage_patients")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:admin_manage_doctors")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:model_insights")).status_code, 200)
        api_resp = self.client.get(reverse("healthcare:api_admin_charts"))
        self.assertEqual(api_resp.status_code, 200)
        self.assertIn("risk_counts", api_resp.json())

    def test_all_patient_and_doctor_views_render_cleanly(self):
        # Public views
        self.assertEqual(self.client.get(reverse("accounts:home")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:doctor_login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:admin_login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("accounts:register")).status_code, 200)

        # Patient views
        self.client.force_login(self.patient_user)
        self.assertEqual(self.client.get(reverse("healthcare:patient_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:patient_profile_edit")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:patient_history")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:predict_risk")).status_code, 200)
        self.assertEqual(self.client.get(reverse("healthcare:api_patient_charts")).status_code, 200)

        # Doctor views
        self.client.force_login(self.doctor_user)
        self.assertEqual(self.client.get(reverse("healthcare:doctor_dashboard")).status_code, 200)
        self.assertEqual(
            self.client.get(reverse("healthcare:doctor_patient_detail", args=[self.patient.id])).status_code,
            200,
        )

    def test_seed_demo_data_command(self):
        call_command("seed_demo_data")
        self.assertTrue(User.objects.filter(username="admin_demo").exists())
        self.assertTrue(User.objects.filter(username="dr_sharma").exists())
        self.assertTrue(User.objects.filter(username="patient_alice").exists())
        self.assertGreaterEqual(PredictionRecord.objects.count(), 3)
        self.assertGreaterEqual(Consultation.objects.count(), 2)
