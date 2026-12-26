"""DRF Views & Throttled Endpoints for Varion."""

import hashlib
import random
from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from transit.models import DisruptionAlert, TransitNode
from transit.serializers import (
    AlertIngestSerializer,
    AlertVoteSerializer,
    CommuteChatSerializer,
    DisruptionAlertSerializer,
    SimulationRequestSerializer,
    TransitNodeSerializer,
)
from transit.services.ai_reasoning import (
    answer_commute_question,
    generate_tactical_briefing,
    parse_disruption_alert,
)
from transit.services.security import SSRFValidationError, safe_fetch_url
from transit.services.simulator import MonteCarloEngine
from transit.services.weather import fetch_region_weather


class SimulationRateThrottle(AnonRateThrottle):
    scope = "simulation"


class AIIngestRateThrottle(AnonRateThrottle):
    scope = "ai_ingest"


class AIChatRateThrottle(AnonRateThrottle):
    scope = "ai_chat"


class HealthCheckView(APIView):
    """Lightweight health check endpoint."""

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "Varion API",
                "nodes_count": TransitNode.objects.count(),
                "active_alerts_count": DisruptionAlert.objects.filter(
                    is_active=True, expires_at__gt=timezone.now()
                ).count(),
            }
        )


class TransitNodeListView(APIView):
    """List all Bengaluru transit hubs for origin/destination selection."""

    def get(self, request):
        nodes = TransitNode.objects.all()
        return Response(TransitNodeSerializer(nodes, many=True).data)


class SimulateCommuteView(APIView):
    """
    Execute 5,000-iteration vectorized Monte Carlo simulation across multi-modal routes
    and return percentile metrics, distribution curves, and AI tactical briefing.
    """

    throttle_classes = [SimulationRateThrottle, UserRateThrottle]

    def post(self, request):
        serializer = SimulationRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        origin = get_object_or_404(TransitNode, slug=data["origin_slug"])
        destination = get_object_or_404(TransitNode, slug=data["destination_slug"])

        planned_departure = data.get("planned_departure")
        weather_info = fetch_region_weather(
            origin.latitude,
            origin.longitude,
            target_time=planned_departure,
        )
        effective_weather = (
            weather_info["weather_scenario"]
            if data["weather_scenario"] == "auto"
            else data["weather_scenario"]
        )

        engine = MonteCarloEngine(iterations=data["iterations"])
        try:
            sim_result = engine.simulate(
                origin=origin,
                destination=destination,
                hard_deadline=data["hard_deadline"],
                planned_departure=planned_departure,
                risk_tolerance=data["risk_tolerance"],
                weather_scenario=effective_weather,
                priority_mode=data["priority_mode"],
                muted_alert_ids=data.get("muted_alert_ids", []),
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        sim_result["weather_info"] = weather_info
        sim_result["weather_is_custom"] = data["weather_scenario"] != "auto"

        routes = sim_result["routes"]
        rec_idx = sim_result["recommended_route_index"]
        rec_route = routes[rec_idx]
        # Pick the primary non-recommended route (preferring direct_cab/direct_road) for contrast
        cmp_route = None
        for idx, r in enumerate(routes):
            if idx != rec_idx:
                cmp_route = r
                if r["strategy_key"] in ("direct_cab", "direct_road"):
                    break

        briefing = generate_tactical_briefing(
            origin_name=origin.name,
            destination_name=destination.name,
            weather_scenario=effective_weather,
            risk_tolerance_label=sim_result["risk_tolerance_label"],
            recommended_route=rec_route,
            comparison_route=cmp_route,
        )
        sim_result["tactical_briefing"] = briefing.model_dump()
        return Response(sim_result, status=status.HTTP_200_OK)


class DisruptionAlertListView(APIView):
    """List active, non-expired civic & traffic disruption alerts."""

    def get(self, request):
        alerts = DisruptionAlert.objects.filter(
            is_active=True, expires_at__gt=timezone.now()
        ).order_by("-created_at")[:25]
        return Response(DisruptionAlertSerializer(alerts, many=True).data)


class DisruptionAlertIngestView(APIView):
    """
    Ingest a raw civic/traffic alert (or SSRF-validated allowlisted feed URL),
    parse it with prompt-injection-hardened AI/fallback reasoning, and store it.
    """

    throttle_classes = [AIIngestRateThrottle, UserRateThrottle]

    def post(self, request):
        serializer = AlertIngestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        raw_text = data["raw_text"]
        source_url = data.get("source_url", "")
        preview_only = bool(data.get("preview_only", False))
        if source_url and not raw_text:
            try:
                raw_text = safe_fetch_url(source_url)
            except SSRFValidationError as exc:
                return Response(
                    {"detail": f"URL blocked by SSRF policy: {exc}"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            except Exception:
                return Response(
                    {"detail": "Failed to fetch external feed within timeout."},
                    status=status.HTTP_502_BAD_GATEWAY,
                )

        parsed = parse_disruption_alert(raw_text)
        if preview_only:
            return Response(
                {
                    "preview": True,
                    **parsed.model_dump(),
                },
                status=status.HTTP_200_OK,
            )

        now = timezone.now()
        # 1. Lazy pruning (1-in-50 requests) of inactive alerts older than 7 days
        if random.randint(1, 50) == 1:
            cutoff = now - timedelta(days=7)
            DisruptionAlert.objects.filter(is_active=False, expires_at__lt=cutoff).delete()

        # 2. Negation / "cleared" report deactivates matching active alerts
        if parsed.is_cleared:
            target_zones = set(parsed.affected_zones or [])
            target_modes = set(parsed.affected_modes or [])
            candidates = DisruptionAlert.objects.filter(is_active=True, expires_at__gt=now)
            cleared_ids = []
            for a in candidates:
                z_overlap = bool(target_zones.intersection(set(a.affected_zones or [])))
                m_overlap = bool(target_modes.intersection(set(a.affected_modes or [])))
                if z_overlap and m_overlap:
                    a.is_active = False
                    a.cleared_votes = max(a.cleared_votes + 1, 3)
                    a.save(update_fields=["is_active", "cleared_votes"])
                    cleared_ids.append(a.id)
            return Response(
                {
                    "is_cleared": True,
                    "cleared_count": len(cleared_ids),
                    "cleared_alert_ids": cleared_ids,
                    "summary": parsed.summary,
                    "affected_zones": parsed.affected_zones,
                    "affected_modes": parsed.affected_modes,
                    "reasoning_source": parsed.reasoning_source,
                },
                status=status.HTTP_200_OK,
            )

        # 3. Smart 60-minute deduplication & merge
        content_hash = hashlib.sha256(raw_text.strip().lower().encode("utf-8")).hexdigest()
        window_start = now - timedelta(minutes=60)
        new_expires = now + timedelta(hours=parsed.ttl_hours)
        recent_same_cat = DisruptionAlert.objects.filter(
            is_active=True,
            expires_at__gt=now,
            created_at__gte=window_start,
            category=parsed.category,
        )
        new_zones = set(parsed.affected_zones or [])
        new_modes = set(parsed.affected_modes or [])
        existing = None
        for a in recent_same_cat:
            if a.content_hash == content_hash or (
                new_zones.intersection(set(a.affected_zones or []))
                and new_modes.intersection(set(a.affected_modes or []))
            ):
                existing = a
                break

        if existing is not None:
            existing.report_count += 1
            existing.severity_multiplier = max(existing.severity_multiplier, parsed.severity_multiplier)
            existing.expires_at = max(existing.expires_at, new_expires)
            existing.save(update_fields=["report_count", "severity_multiplier", "expires_at"])
            payload = DisruptionAlertSerializer(existing).data
            payload["merged"] = True
            payload["reasoning_source"] = parsed.reasoning_source
            return Response(payload, status=status.HTTP_200_OK)

        trust_level = "official_feed" if source_url else "community_unverified"
        alert = DisruptionAlert.objects.create(
            title=parsed.title,
            raw_text=raw_text[:600],
            source_name=data["source_name"],
            source_url=source_url,
            affected_zones=parsed.affected_zones,
            affected_modes=parsed.affected_modes,
            severity_multiplier=parsed.severity_multiplier,
            category=parsed.category,
            trust_level=trust_level,
            content_hash=content_hash,
            report_count=1,
            cleared_votes=0,
            summary=parsed.summary,
            expires_at=new_expires,
            is_active=True,
        )
        payload = DisruptionAlertSerializer(alert).data
        payload["merged"] = False
        payload["reasoning_source"] = parsed.reasoning_source
        return Response(payload, status=status.HTTP_201_CREATED)


class DisruptionAlertVoteView(APIView):
    """Crowd feedback vote endpoint: 'still_active' extends TTL, 3 'cleared' votes deactivate."""

    throttle_classes = [AIIngestRateThrottle, UserRateThrottle]

    def post(self, request, pk: int):
        alert = get_object_or_404(DisruptionAlert, pk=pk)
        serializer = AlertVoteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        vote = serializer.validated_data["vote"]

        if vote == "cleared":
            alert.cleared_votes += 1
            if alert.cleared_votes >= 3:
                alert.is_active = False
            alert.save(update_fields=["cleared_votes", "is_active"])
        else:
            alert.report_count += 1
            alert.expires_at = max(alert.expires_at, timezone.now()) + timedelta(minutes=30)
            alert.save(update_fields=["report_count", "expires_at"])

        return Response(DisruptionAlertSerializer(alert).data, status=status.HTTP_200_OK)


class CommuteAssistantView(APIView):
    """
    Interactive AI Commute Q&A endpoint automatically fed with live IST time,
    Monte Carlo simulation metrics, and active Bengaluru disruption alerts.
    """

    throttle_classes = [AIChatRateThrottle, UserRateThrottle]

    def post(self, request):
        serializer = CommuteChatSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        active_alerts = list(
            DisruptionAlert.objects.filter(
                is_active=True, expires_at__gt=timezone.now()
            ).values("id", "title", "severity_multiplier", "affected_zones", "affected_modes", "summary")[:10]
        )

        result = answer_commute_question(
            question=data["question"],
            sim_context=data["simulation_context"],
            active_alerts=active_alerts,
            history=data.get("history", []),
        )
        return Response(result.model_dump(), status=status.HTTP_200_OK)

