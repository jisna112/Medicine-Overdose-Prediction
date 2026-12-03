"""Role-based access control decorators for Patient, Doctor, and Admin views."""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def role_required(*allowed_roles):
    """Ensure authenticated user holds one of the allowed roles."""

    def decorator(view_func):
        @login_required
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = request.user
            if user.is_superuser and "admin" in allowed_roles:
                return view_func(request, *args, **kwargs)
            if user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            messages.error(
                request,
                "You do not have permission to access that section with your current account role.",
            )
            return redirect("accounts:role_redirect")

        return _wrapped

    return decorator


patient_required = role_required("patient")
doctor_required = role_required("doctor")
admin_required = role_required("admin")
