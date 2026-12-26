"""Celery background tasks for periodic traffic sampling & alert expiration."""

from celery import shared_task
from django.utils import timezone
import numpy as np

from transit.models import CorridorSegment, DisruptionAlert, TravelObservation


@shared_task
def sample_corridor_observations() -> int:
    """Periodically sample synthetic-bootstrapped travel observations for active segments."""
    now = timezone.localtime(timezone.now())
    day_of_week = now.weekday()
    time_bucket = (now.hour * 60 + now.minute) // 15
    is_rush = (8 <= now.hour <= 11) or (17 <= now.hour <= 21)

    rng = np.random.default_rng()
    created_count = 0
    batch = []

    for seg in CorridorSegment.objects.filter(is_active=True):
        rush_mult = 1.25 if (is_rush and seg.mode in ("cab", "auto", "bus")) else 1.0
        mean = seg.base_duration_min * rush_mult
        std = max(0.5, seg.base_std_min * rush_mult)
        sample = float(np.clip(rng.normal(mean, std), 0.5, 300.0))
        batch.append(
            TravelObservation(
                segment=seg,
                day_of_week=day_of_week,
                time_bucket=time_bucket,
                rainfall_mm=0.0,
                event_flag="rush_hour" if is_rush else "",
                observed_duration_min=round(sample, 2),
                recorded_at=now,
            )
        )
        created_count += 1

    if batch:
        TravelObservation.objects.bulk_create(batch)
    return created_count


@shared_task
def deactivate_expired_alerts() -> int:
    """Mark expired civic disruption alerts inactive and prune inactive ones older than 7 days."""
    from datetime import timedelta

    now = timezone.now()
    deactivated = DisruptionAlert.objects.filter(
        is_active=True, expires_at__lte=now
    ).update(is_active=False)
    cutoff = now - timedelta(days=7)
    DisruptionAlert.objects.filter(is_active=False, expires_at__lt=cutoff).delete()
    return deactivated
