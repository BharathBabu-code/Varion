from django.urls import path

from transit.views import (
    CommuteAssistantView,
    DisruptionAlertIngestView,
    DisruptionAlertListView,
    DisruptionAlertVoteView,
    HealthCheckView,
    SimulateCommuteView,
    TransitNodeListView,
)

urlpatterns = [
    path("health/", HealthCheckView.as_view(), name="health-check"),
    path("nodes/", TransitNodeListView.as_view(), name="transit-nodes"),
    path("simulate/", SimulateCommuteView.as_view(), name="simulate-commute"),
    path("alerts/", DisruptionAlertListView.as_view(), name="disruption-alerts"),
    path("alerts/ingest/", DisruptionAlertIngestView.as_view(), name="disruption-alert-ingest"),
    path("alerts/<int:pk>/vote/", DisruptionAlertVoteView.as_view(), name="disruption-alert-vote"),
    path("chat/", CommuteAssistantView.as_view(), name="commute-chat"),
]
