from django.contrib import admin
from transit.models import CorridorSegment, DisruptionAlert, TransitNode, TravelObservation

admin.site.register(TransitNode)
admin.site.register(CorridorSegment)
admin.site.register(TravelObservation)
admin.site.register(DisruptionAlert)
