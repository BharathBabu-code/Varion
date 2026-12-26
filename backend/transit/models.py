"""Data models for Varion's multi-modal Bengaluru transit graph."""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone


class TransitNode(models.Model):
    """A major Bengaluru transit hub, metro station, tech park, or airport terminal."""

    HUB_TYPES = [
        ("metro_hub", "Metro Hub"),
        ("tech_park", "Tech Park"),
        ("junction", "Major Junction"),
        ("airport", "Airport Terminal"),
        ("residential", "Residential / Commercial Hub"),
    ]

    name = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    zone_tag = models.CharField(max_length=64, db_index=True)
    hub_type = models.CharField(max_length=32, choices=HUB_TYPES, default="junction")
    latitude = models.FloatField()
    longitude = models.FloatField()
    description = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.zone_tag})"


class CorridorSegment(models.Model):
    """Directed multi-modal edge between two TransitNodes."""

    MODES = [
        ("cab", "Cab / Taxi"),
        ("auto", "Auto Rickshaw"),
        ("metro", "Namma Metro"),
        ("bus", "Airport / BMTC Bus"),
        ("walk", "Walk"),
        ("transfer_wait", "Transfer Wait"),
    ]

    origin = models.ForeignKey(
        TransitNode, on_delete=models.CASCADE, related_name="outgoing_segments"
    )
    destination = models.ForeignKey(
        TransitNode, on_delete=models.CASCADE, related_name="incoming_segments"
    )
    mode = models.CharField(max_length=24, choices=MODES, db_index=True)
    label = models.CharField(max_length=160, blank=True, default="")
    distance_km = models.FloatField(validators=[MinValueValidator(0.0)])
    base_duration_min = models.FloatField(validators=[MinValueValidator(0.5)])
    base_std_min = models.FloatField(validators=[MinValueValidator(0.1)])
    base_cost_inr = models.PositiveIntegerField(default=0)
    weather_sensitivity = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(2.5)],
        help_text="0.0 = weather-immune (underground/elevated metro), 1.0+ = exposed road",
    )
    route_geometry = models.JSONField(
        default=list,
        blank=True,
        help_text="List of [lat, lng] coordinates for map corridor overlay.",
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["origin__name", "destination__name", "mode"]
        indexes = [
            models.Index(fields=["origin", "destination", "mode"]),
        ]

    def __str__(self) -> str:
        return f"{self.origin.slug} -> {self.destination.slug} [{self.mode}]"


class TravelObservation(models.Model):
    """Historical or synthetic-bootstrapped duration sample for a corridor segment."""

    segment = models.ForeignKey(
        CorridorSegment, on_delete=models.CASCADE, related_name="observations"
    )
    day_of_week = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(6)],
        help_text="0=Monday .. 6=Sunday",
    )
    time_bucket = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(95)],
        help_text="15-minute bucket index (0..95)",
    )
    rainfall_mm = models.FloatField(default=0.0, validators=[MinValueValidator(0.0)])
    event_flag = models.CharField(max_length=64, blank=True, default="")
    observed_duration_min = models.FloatField(validators=[MinValueValidator(0.5)])
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["segment", "day_of_week", "time_bucket"]),
        ]

    def __str__(self) -> str:
        return f"{self.segment} @ d={self.day_of_week} b={self.time_bucket}: {self.observed_duration_min:.1f}m"


class DisruptionAlert(models.Model):
    """Civic or traffic disruption alert with LLM/rule-parsed severity & zone tags."""

    title = models.CharField(max_length=200)
    raw_text = models.TextField(max_length=600)
    source_name = models.CharField(max_length=120, default="Bengaluru Traffic Police / Civic Feed")
    source_url = models.URLField(max_length=500, blank=True, default="")
    affected_zones = models.JSONField(default=list)
    affected_modes = models.JSONField(default=list)
    severity_multiplier = models.FloatField(
        default=1.0,
        validators=[MinValueValidator(0.8), MaxValueValidator(3.0)],
    )
    category = models.CharField(max_length=32, default="congestion")
    trust_level = models.CharField(max_length=24, default="official_feed")
    content_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)
    report_count = models.PositiveIntegerField(default=1)
    cleared_votes = models.PositiveIntegerField(default=0)
    summary = models.TextField(blank=True, default="")
    expires_at = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_active", "expires_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.title} ({self.severity_multiplier:.2f}x)"
