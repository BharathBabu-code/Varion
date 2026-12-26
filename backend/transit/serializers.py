"""DRF Serializers with strict input validation for Varion."""

from django.conf import settings
from django.utils import timezone
from rest_framework import serializers

from transit.models import DisruptionAlert, TransitNode
from transit.services.security import sanitize_plain_text


class TransitNodeSerializer(serializers.ModelSerializer):
    class Meta:
        model = TransitNode
        fields = [
            "id",
            "name",
            "slug",
            "zone_tag",
            "hub_type",
            "latitude",
            "longitude",
            "description",
        ]


class DisruptionAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = DisruptionAlert
        fields = [
            "id",
            "title",
            "source_name",
            "affected_zones",
            "affected_modes",
            "severity_multiplier",
            "category",
            "trust_level",
            "report_count",
            "cleared_votes",
            "summary",
            "expires_at",
            "created_at",
            "is_active",
        ]


class SimulationRequestSerializer(serializers.Serializer):
    origin_slug = serializers.SlugField(max_length=120)
    destination_slug = serializers.SlugField(max_length=120)
    planned_departure = serializers.DateTimeField(required=False, allow_null=True)
    hard_deadline = serializers.DateTimeField()
    risk_tolerance = serializers.ChoiceField(
        choices=["aggressive", "balanced", "zero_risk"],
        default="balanced",
    )
    weather_scenario = serializers.ChoiceField(
        choices=["auto", "clear", "light_drizzle", "heavy_downpour"],
        default="auto",
    )
    priority_mode = serializers.ChoiceField(
        choices=["time_reliability", "lowest_cost", "balanced"],
        default="time_reliability",
    )
    iterations = serializers.IntegerField(
        min_value=500,
        max_value=getattr(settings, "MAX_MONTE_CARLO_ITERATIONS", 5000),
        default=5000,
    )
    muted_alert_ids = serializers.ListField(
        child=serializers.IntegerField(min_value=1),
        required=False,
        default=list,
        max_length=50,
    )

    def validate(self, attrs):
        if attrs["origin_slug"] == attrs["destination_slug"]:
            raise serializers.ValidationError(
                "Origin and destination hubs must be different."
            )
        return attrs


class AlertIngestSerializer(serializers.Serializer):
    raw_text = serializers.CharField(max_length=600, required=False, allow_blank=True)
    source_url = serializers.URLField(max_length=500, required=False, allow_blank=True)
    source_name = serializers.CharField(
        max_length=120, required=False, default="Manual Civic Feed"
    )
    duration_hours = serializers.IntegerField(min_value=1, max_value=24, default=3)
    preview_only = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        raw_text = sanitize_plain_text(attrs.get("raw_text", ""), max_length=600)
        source_url = (attrs.get("source_url") or "").strip()
        if not raw_text and not source_url:
            raise serializers.ValidationError(
                "Provide either raw_text or an allowlisted HTTPS source_url."
            )
        if raw_text and not source_url and len(raw_text) < 10:
            raise serializers.ValidationError(
                "Alert text must be at least 10 characters long."
            )
        attrs["raw_text"] = raw_text
        attrs["source_name"] = sanitize_plain_text(
            attrs.get("source_name", "Manual Civic Feed"), max_length=120
        ) or "Manual Civic Feed"
        return attrs


class AlertVoteSerializer(serializers.Serializer):
    vote = serializers.ChoiceField(choices=["still_active", "cleared"])


class CommuteChatSerializer(serializers.Serializer):
    question = serializers.CharField(max_length=500)
    simulation_context = serializers.DictField()
    history = serializers.ListField(
        child=serializers.DictField(), required=False, default=list, max_length=12
    )

    def validate_question(self, value: str) -> str:
        cleaned = sanitize_plain_text(value, max_length=500)
        if not cleaned:
            raise serializers.ValidationError("Question cannot be empty.")
        return cleaned

