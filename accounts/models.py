"""Custom User model mapped to the `users` table in MySQL."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Application user supporting Patient, Doctor, and Admin roles."""

    class Role(models.TextChoices):
        PATIENT = "patient", "Patient"
        DOCTOR = "doctor", "Doctor"
        ADMIN = "admin", "Administrator"

    email = models.EmailField(unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.PATIENT,
        db_index=True,
    )
    phone = models.CharField(max_length=20, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users"
        ordering = ["-created_at"]

    @property
    def display_name(self) -> str:
        full = f"{self.first_name} {self.last_name}".strip()
        return full or self.username

    def is_patient(self) -> bool:
        return self.role == self.Role.PATIENT

    def is_doctor(self) -> bool:
        return self.role == self.Role.DOCTOR

    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN or self.is_superuser
