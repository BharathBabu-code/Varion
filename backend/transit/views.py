"""DRF Views & Throttled Endpoints for TailRisk Transit."""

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


class HealthCheckView(APIView):
    """Lightweight health check endpoint."""

    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "TailRisk Transit API",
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
        alert = DisruptionAlert.objects.create(
            title=parsed.title,
            raw_text=raw_text[:2000],
            source_name=data["source_name"],
            source_url=source_url,
            affected_zones=parsed.affected_zones,
            affected_modes=parsed.affected_modes,
            severity_multiplier=parsed.severity_multiplier,
            summary=parsed.summary,
            expires_at=timezone.now() + timedelta(hours=data["duration_hours"]),
            is_active=True,
        )
        payload = DisruptionAlertSerializer(alert).data
        payload["reasoning_source"] = parsed.reasoning_source
        return Response(payload, status=status.HTTP_201_CREATED)


class CommuteAssistantView(APIView):
    """
    Interactive AI Commute Q&A endpoint automatically fed with live IST time,
    Monte Carlo simulation metrics, and active Bengaluru disruption alerts.
    """

    throttle_classes = [AIIngestRateThrottle, UserRateThrottle]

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

