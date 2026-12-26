"""Celery app initialization for TailRisk Transit."""

import os
from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tailrisk_project.settings")

app = Celery("tailrisk_project")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
