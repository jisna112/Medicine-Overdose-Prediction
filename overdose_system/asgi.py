"""ASGI config for Medicine Overdose Risk Prediction System."""

import os
from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "overdose_system.settings")
application = get_asgi_application()
