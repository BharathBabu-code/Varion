"""Management command to seed verified December 26, 2026 Bengaluru multi-modal transit data."""

from datetime import timedelta

import numpy as np
from django.core.management.base import BaseCommand
from django.utils import timezone

from transit.models import CorridorSegment, DisruptionAlert, TransitNode, TravelObservation


NODES_DATA = [
    ("Silk Board Junction", "silk-board", "silk_board", "junction", 12.9177, 77.6238, "Central Silk Board Yellow Line Metro (operational) & ORR KIA-8 hub"),
    ("HSR Layout (27th Main)", "hsr-layout", "hsr_layout", "residential", 12.9121, 77.6446, "Nearest metro: Silk Board (Yellow Line); KIA-7A airport bus"),
    ("Indiranagar Metro", "indiranagar", "indiranagar", "metro_hub", 12.9784, 77.6408, "Purple Line Metro & Vayu Vajra KIA-4/4A hub"),
    ("MG Road Metro", "mg-road", "mg_road", "metro_hub", 12.9756, 77.6066, "Purple Line Metro (CBD) & KIA-7A Manipal Centre stop"),
    ("Whitefield (ITPL)", "whitefield", "whitefield", "tech_park", 12.9850, 77.7366, "ITPL & Pattandur Agrahara Purple Line Metro (12 hops from Indiranagar)"),
    ("Electronic City Phase 1", "electronic-city", "electronic_city", "tech_park", 12.8452, 77.6602, "Yellow Line Metro (Electronic City Stn) & Vayu Vajra KIA-8/8E"),
    ("Hebbal Flyover", "hebbal", "hebbal", "junction", 13.0425, 77.5908, "Verified NH-44 Hebbal Flyover junction (loops opened Aug 2025 & Jan 2026)"),
    ("Kempegowda Airport T1", "airport-t1", "airport_t1", "airport", 13.1986, 77.7066, "BLR Domestic Terminal T1 (App-cab pickup at P3/P4; 550-700m walk/shuttle)"),
    ("Kempegowda Airport T2", "airport-t2", "airport_t2", "airport", 13.1995, 77.7102, "BLR Terminal T2 (2.1km loop; free 24x7 shuttle from T1 every 5-10 min)"),
    ("Koramangala (Sony World)", "koramangala", "koramangala", "residential", 12.9352, 77.6245, "80ft Rd Junction; served directly by Vayu Vajra KIA-7A"),
    ("Marathahalli (ORR)", "marathahalli", "marathahalli", "junction", 12.9592, 77.6974, "Kalamandira / Marathahalli Bridge on ORR (Blue Line Phase 2A trial runs)"),
    ("Majestic Interchange", "majestic", "majestic", "metro_hub", 12.9757, 77.5728, "Nadaprabhu Kempegowda Metro Interchange (Purple ↔ Green) & KIA-9 hub"),
    # New Pink Line elevated nodes (opened 13 Nov 2026)
    ("Jayadeva Hospital Interchange", "jayadeva-hospital", "jayadeva_hospital", "metro_hub", 12.9173, 77.5997, "Namma Metro Yellow ↔ Pink Line interchange (elevated section opened 13 Nov 2026)"),
    ("Kalena Agrahara (Pink Line)", "kalena-agrahara", "kalena_agrahara", "metro_hub", 12.8758, 77.5959, "Namma Metro Pink Line southern elevated terminus (Bannerghatta Rd, opened 13 Nov 2026)"),
]


def _interp_line(a, b, mid_offset=(0.0, 0.0)):
    """Create a 3-point [lat, lng] polyline for realistic Leaflet corridor rendering."""
    mid_lat = (a[0] + b[0]) / 2.0 + mid_offset[0]
    mid_lng = (a[1] + b[1]) / 2.0 + mid_offset[1]
    return [
        [round(a[0], 5), round(a[1], 5)],
        [round(mid_lat, 5), round(mid_lng, 5)],
        [round(b[0], 5), round(b[1], 5)],
    ]


def _official_auto_meter_fare(distance_km: float) -> int:
    """Bengaluru Urban RTA official auto meter tariff (eff. 1 Aug 2025): ₹36 first 2 km + ₹18/km."""
    return int(round(36.0 + max(0.0, distance_km - 2.0) * 18.0))


def _time_of_day_multiplier(hour: int, is_weekend: bool, mode: str) -> float:
    """Smooth Bengaluru hourly congestion curve for seeding all 7 days × 24 hours."""
    if mode in ("metro", "walk"):
        return 1.0
    if is_weekend:
        if 11 <= hour <= 14 or 17 <= hour <= 21:
            return 1.15
        if 0 <= hour <= 6:
            return 0.85
        return 1.0
    # Weekday tidal/peak curve
    if 8 <= hour <= 10:
        return 1.30
    if 17 <= hour <= 20:
        return 1.35
    if 11 <= hour <= 16:
        return 1.08
    if 21 <= hour <= 22:
        return 1.02
    return 0.82


class Command(BaseCommand):
    help = "Seed verified Dec 26, 2026 Bengaluru TransitNodes (incl. Pink Line), CorridorSegments, 7-day TravelObservations, and DisruptionAlerts."

    def handle(self, *args, **options):
        self.stdout.write("Seeding verified December 26, 2026 Varion Bengaluru graph...")

        nodes = {}
        for name, slug, zone_tag, hub_type, lat, lng, desc in NODES_DATA:
            node, _ = TransitNode.objects.update_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "zone_tag": zone_tag,
                    "hub_type": hub_type,
                    "latitude": lat,
                    "longitude": lng,
                    "description": desc,
                },
            )
            nodes[slug] = node

        CorridorSegment.objects.all().delete()

        def add_seg(
            orig,
            dest,
            mode,
            dist_km,
            dur_min,
            std_min,
            cost_inr,
            weather_sens,
            label="",
            offset=(0.0, 0.0),
            bidirectional=True,
        ):
            o_node = nodes[orig]
            d_node = nodes[dest]
            geom = _interp_line(
                (o_node.latitude, o_node.longitude),
                (d_node.latitude, d_node.longitude),
                offset,
            )
            CorridorSegment.objects.create(
                origin=o_node,
                destination=d_node,
                mode=mode,
                label=label or f"{mode.title()}: {o_node.name} → {d_node.name}",
                distance_km=dist_km,
                base_duration_min=dur_min,
                base_std_min=std_min,
                base_cost_inr=cost_inr,
                weather_sensitivity=weather_sens,
                route_geometry=geom,
            )
            if bidirectional:
                CorridorSegment.objects.create(
                    origin=d_node,
                    destination=o_node,
                    mode=mode,
                    label=label or f"{mode.title()}: {d_node.name} → {o_node.name}",
                    distance_km=dist_km,
                    base_duration_min=dur_min,
                    base_std_min=std_min,
                    base_cost_inr=cost_inr,
                    weather_sensitivity=weather_sens,
                    route_geometry=list(reversed(geom)),
                )

        # 1. Namma Metro (Purple, Yellow→Green, and Pink Line elevated opened 14 Nov 2026)
        # Note: Simulator computes unified BMRCL slab fare across consecutive metro segments (max ₹90).
        # Redundant silk-board <-> majestic shortcut removed so all Yellow<->Green traffic routes via jayadeva-hospital.
        add_seg("majestic", "mg-road", "metro", 3.8, 8.0, 1.2, 20, 0.03, "Namma Metro Purple Line (Majestic ↔ MG Rd)")
        add_seg("mg-road", "indiranagar", "metro", 3.7, 7.5, 1.2, 20, 0.03, "Namma Metro Purple Line (MG Rd ↔ Indiranagar)")
        add_seg("indiranagar", "whitefield", "metro", 14.5, 27.0, 2.5, 60, 0.04, "Namma Metro Purple Line (Indiranagar ↔ ITPL)")
        add_seg("electronic-city", "silk-board", "metro", 8.9, 17.0, 2.0, 40, 0.04, "Namma Metro Yellow Line (Electronic City ↔ Silk Board)")
        add_seg("silk-board", "jayadeva-hospital", "metro", 2.4, 6.0, 1.0, 10, 0.04, "Namma Metro Yellow Line (Silk Board ↔ Jayadeva Hospital)")
        add_seg("jayadeva-hospital", "majestic", "metro", 9.2, 21.0, 2.2, 60, 0.04, "Namma Metro Yellow→Green Line (Jayadeva ↔ RV Rd ↔ Majestic)")
        add_seg("kalena-agrahara", "jayadeva-hospital", "metro", 5.9, 11.0, 1.8, 20, 0.04, "Namma Metro Pink Line Elevated (Kalena Agrahara ↔ Jayadeva Hospital)")

        # 2. Auto-Rickshaw Feeders (Official Bengaluru Urban RTA 1 Aug 2025 Meter Tariff: ₹36 + ₹18/km after 2 km)
        for orig, dest, dist, dur, std, wsens, lbl, off in [
            ("hsr-layout", "silk-board", 2.5, 10.0, 3.5, 0.85, "Auto Feeder HSR (27th Main) ↔ Silk Board Metro", (0.0, 0.0)),
            ("hsr-layout", "indiranagar", 8.2, 26.0, 8.0, 0.95, "Auto via 100ft Rd / Ejipura", (0.004, -0.005)),
            ("silk-board", "indiranagar", 8.5, 28.0, 9.0, 1.0, "Auto via Inner Ring Rd", (0.003, -0.004)),
            ("koramangala", "silk-board", 4.2, 14.0, 4.5, 0.9, "Auto Feeder Koramangala ↔ Silk Board Metro", (0.0, 0.0)),
            ("koramangala", "hsr-layout", 4.5, 15.0, 5.0, 0.9, "Auto via Agara / 27th Main (Koramangala ↔ HSR)", (0.0, 0.0)),
            ("koramangala", "indiranagar", 5.8, 19.0, 6.0, 0.9, "Auto via Domlur Flyover", (0.002, 0.002)),
            ("koramangala", "mg-road", 6.5, 21.0, 6.5, 0.9, "Auto via Richmond / Residency Rd", (0.0, 0.0)),
            ("koramangala", "jayadeva-hospital", 4.5, 15.0, 4.8, 0.9, "Auto Feeder Koramangala ↔ Jayadeva Hospital Metro", (0.0, 0.0)),
            ("jayadeva-hospital", "hsr-layout", 4.8, 16.0, 5.0, 0.9, "Auto via BTM / ORR (Jayadeva ↔ HSR Layout)", (0.0, 0.0)),
            ("indiranagar", "mg-road", 4.2, 14.0, 4.5, 0.9, "Auto via CMH Rd / MG Rd", (0.0, 0.0)),
            ("marathahalli", "whitefield", 6.2, 22.0, 7.5, 1.0, "Auto via Kundalahalli Gate", (0.0, 0.0)),
            ("marathahalli", "indiranagar", 7.8, 25.0, 7.5, 0.95, "Auto via HAL Old Airport Rd", (0.0, 0.0)),
            ("electronic-city", "silk-board", 9.5, 32.0, 9.5, 0.9, "Auto via Hosur Rd (Surface)", (0.0, 0.0)),
            ("hebbal", "mg-road", 8.0, 25.0, 8.0, 0.95, "Auto via Mekhri Circle / Ballari Rd", (0.0, 0.0)),
            ("hebbal", "majestic", 9.3, 27.0, 7.5, 0.95, "Auto via Sankey Tank / Bellary Rd", (0.0, 0.0)),
        ]:
            add_seg(orig, dest, "auto", dist, dur, std, _official_auto_meter_fare(dist), wsens, lbl, off)

        # 3. Direct Cab Corridors (Karnataka Uniform Sedan Tariff + 5% GST + 2026 NHAI Tolls)
        add_seg("hsr-layout", "whitefield", "cab", 17.5, 52.0, 19.0, 518, 1.25, "Direct Cab via ORR Bellandur–Marathahalli", (-0.008, 0.009))
        add_seg("silk-board", "whitefield", "cab", 19.0, 58.0, 22.0, 562, 1.35, "Direct Cab via ORR (Silk Board ↔ ITPL)", (-0.009, 0.01))
        add_seg("koramangala", "whitefield", "cab", 16.0, 48.0, 16.5, 474, 1.2, "Direct Cab via HAL–Marathahalli", (-0.004, 0.008))
        add_seg("indiranagar", "whitefield", "cab", 14.8, 42.0, 15.0, 438, 1.2, "Direct Cab via Old Madras Rd / KR Puram", (0.006, 0.004))
        add_seg("mg-road", "whitefield", "cab", 19.5, 54.0, 18.5, 576, 1.25, "Direct Cab via Old Airport Rd", (0.004, 0.006))
        add_seg("electronic-city", "whitefield", "cab", 26.0, 68.0, 24.0, 768, 1.3, "Direct Cab via ORR / Sarjapur", (-0.01, 0.012))
        add_seg("electronic-city", "mg-road", "cab", 18.5, 48.0, 16.0, 612, 1.15, "Direct Cab via Hosur Rd Elevated (incl. ₹65 toll)", (0.002, -0.005))
        add_seg("electronic-city", "hsr-layout", "cab", 10.5, 30.0, 10.0, 377, 1.15, "Direct Cab via Hosur Rd Elevated (incl. ₹65 toll)")
        add_seg("electronic-city", "majestic", "cab", 23.5, 60.0, 20.0, 759, 1.2, "Direct Cab via Hosur Rd Elevated–Lalbagh (incl. ₹65 toll)")
        add_seg("hsr-layout", "mg-road", "cab", 10.2, 34.0, 12.0, 303, 1.1, "Direct Cab via Koramangala–Richmond Rd")
        add_seg("jayadeva-hospital", "mg-road", "cab", 8.5, 28.0, 9.5, 253, 1.15, "Direct Cab via Bannerghatta–Hosur Rd (Jayadeva ↔ MG Rd)")
        add_seg("mg-road", "silk-board", "cab", 9.8, 35.0, 13.0, 291, 1.15, "Direct Cab via Adugodi–Hosur Rd")
        add_seg("majestic", "whitefield", "cab", 23.0, 64.0, 22.0, 679, 1.25, "Direct Cab via KR Puram")
        add_seg("kalena-agrahara", "electronic-city", "cab", 12.0, 34.0, 11.0, 356, 1.15, "Direct Cab via Bannerghatta–Begur Rd")

        # Verified Dec 27, 2026 Direct Cab Additions (27 missing pairs + 8 bloated-fallback replacements)
        add_seg("electronic-city", "jayadeva-hospital", "cab", 12.0, 26.0, 10.5, 421, 1.15, "Direct Cab via BETL Elevated–Silk Board–BTM (incl. ₹65 toll)")
        add_seg("electronic-city", "koramangala", "cab", 13.0, 28.0, 11.5, 450, 1.15, "Direct Cab via BETL Elevated–Silk Board–Madiwala (incl. ₹65 toll)")
        add_seg("hebbal", "jayadeva-hospital", "cab", 18.0, 42.0, 15.5, 532, 1.2, "Direct Cab via Mekhri Circle–Palace Rd–Dairy Circle")
        add_seg("hsr-layout", "kalena-agrahara", "cab", 10.5, 28.0, 10.0, 312, 1.15, "Direct Cab via 27th Main–BTM 2nd Stage–Bannerghatta Rd")
        add_seg("hsr-layout", "marathahalli", "cab", 10.5, 26.0, 12.5, 312, 1.3, "Direct Cab via Agara–ORR Bellandur–Ecospace")
        add_seg("indiranagar", "jayadeva-hospital", "cab", 10.5, 28.0, 10.5, 312, 1.15, "Direct Cab via 100ft Rd–Domlur–Koramangala–Dairy Circle")
        add_seg("jayadeva-hospital", "kalena-agrahara", "cab", 6.2, 18.0, 6.5, 185, 1.15, "Direct Cab via Bannerghatta Rd (IIMB ↔ Hulimavu)")
        add_seg("jayadeva-hospital", "silk-board", "cab", 3.0, 11.0, 4.5, 121, 1.2, "Direct Cab via BTM 2nd Stage / ORR")
        add_seg("kalena-agrahara", "koramangala", "cab", 10.8, 30.0, 10.5, 321, 1.15, "Direct Cab via Bannerghatta Rd–Jayadeva–Dairy Circle")
        add_seg("kalena-agrahara", "silk-board", "cab", 9.0, 25.0, 9.5, 268, 1.15, "Direct Cab via Bannerghatta Rd–Jayadeva–BTM/ORR")
        add_seg("koramangala", "marathahalli", "cab", 11.2, 30.0, 12.0, 332, 1.25, "Direct Cab via Ejipura/IRR–HAL Old Airport Rd")
        add_seg("majestic", "marathahalli", "cab", 17.5, 44.0, 16.0, 518, 1.25, "Direct Cab via MG Rd–Domlur–HAL Old Airport Rd")
        add_seg("majestic", "mg-road", "cab", 4.8, 16.0, 6.0, 144, 1.1, "Direct Cab via KG Rd–Vidhana Soudha–Cubbon Park")
        add_seg("mg-road", "marathahalli", "cab", 13.0, 34.0, 13.0, 385, 1.2, "Direct Cab via Trinity–Domlur–HAL Old Airport Rd")
        add_seg("whitefield", "jayadeva-hospital", "cab", 21.5, 52.0, 19.5, 635, 1.25, "Direct Cab via ITPL–ORR Marathahalli–Silk Board–BTM")
        add_seg("whitefield", "kalena-agrahara", "cab", 27.5, 64.0, 22.5, 812, 1.25, "Direct Cab via ITPL–ORR–Silk Board–Bannerghatta Rd")
        # 8 bloated-fallback replacements
        add_seg("hebbal", "kalena-agrahara", "cab", 24.0, 56.0, 18.0, 709, 1.2, "Direct Cab via Mekhri–Palace Rd–Bannerghatta Rd")
        add_seg("indiranagar", "electronic-city", "cab", 18.0, 42.0, 14.5, 597, 1.2, "Direct Cab via Domlur–Koramangala–BETL (incl. ₹65 toll)")
        add_seg("silk-board", "marathahalli", "cab", 11.5, 28.0, 14.0, 341, 1.35, "Direct Cab via ORR (Silk Board ↔ Marathahalli)")
        add_seg("mg-road", "kalena-agrahara", "cab", 14.5, 38.0, 13.0, 429, 1.15, "Direct Cab via Hosur Rd–Bannerghatta Rd")
        add_seg("indiranagar", "kalena-agrahara", "cab", 16.0, 42.0, 14.5, 474, 1.15, "Direct Cab via Domlur–Koramangala–Bannerghatta Rd")
        add_seg("marathahalli", "kalena-agrahara", "cab", 20.5, 50.0, 17.5, 606, 1.25, "Direct Cab via ORR–Silk Board–Bannerghatta Rd")
        add_seg("indiranagar", "hebbal", "cab", 12.5, 34.0, 12.0, 371, 1.2, "Direct Cab via Banaswadi–ORR Nagawara–Hebbal")
        add_seg("majestic", "indiranagar", "cab", 9.5, 26.0, 9.5, 282, 1.15, "Direct Cab via Cubbon Park–MG Rd–CMH Rd")
        # Airport direct cab edges for Jayadeva & Kalena Agrahara
        add_seg("jayadeva-hospital", "airport-t1", "cab", 42.5, 68.0, 23.0, 1373, 1.25, "Direct Cab via Dairy Circle–Mekhri–NH44 (incl. ₹120 toll)")
        add_seg("jayadeva-hospital", "airport-t2", "cab", 44.0, 72.0, 23.5, 1417, 1.25, "Direct Cab via Dairy Circle–Mekhri–NH44 (incl. ₹120 toll)")
        add_seg("kalena-agrahara", "airport-t1", "cab", 48.5, 78.0, 25.5, 1549, 1.25, "Direct Cab via Bannerghatta Rd–Mekhri–NH44 (incl. ₹120 toll)")
        add_seg("kalena-agrahara", "airport-t2", "cab", 50.0, 82.0, 26.5, 1593, 1.25, "Direct Cab via Bannerghatta Rd–Mekhri–NH44 (incl. ₹120 toll)")

        # Airport Direct Cab Corridors (Sadahalli ₹120 NHAI toll included on NH-44 routes; removed NICE label)
        add_seg("hebbal", "airport-t1", "cab", 24.5, 35.0, 11.0, 843, 1.1, "Cab via NH44 Airport Expressway (incl. ₹120 toll)")
        add_seg("hebbal", "airport-t2", "cab", 26.0, 39.0, 11.5, 888, 1.1, "Cab via NH44 Airport Expressway T2 (incl. ₹120 toll)")
        add_seg("hsr-layout", "airport-t1", "cab", 43.0, 78.0, 24.0, 1387, 1.25, "Direct Cab via ORR–Hebbal (HSR ↔ T1)", (0.01, -0.01))
        add_seg("hsr-layout", "airport-t2", "cab", 44.5, 82.0, 25.0, 1431, 1.25, "Direct Cab via ORR–Hebbal (HSR ↔ T2)", (0.01, -0.01))
        add_seg("silk-board", "airport-t1", "cab", 42.0, 76.0, 23.0, 1358, 1.25, "Direct Cab via Hebbal (Silk Board ↔ T1)")
        add_seg("silk-board", "airport-t2", "cab", 43.5, 80.0, 23.5, 1402, 1.25, "Direct Cab via Hebbal (Silk Board ↔ T2)")
        add_seg("indiranagar", "airport-t1", "cab", 35.0, 62.0, 20.0, 1032, 1.2, "Direct Cab via Hennur–Bagalur (Indiranagar ↔ T1)")
        add_seg("indiranagar", "airport-t2", "cab", 36.5, 66.0, 20.5, 1076, 1.2, "Direct Cab via Hennur–Bagalur (Indiranagar ↔ T2)")
        add_seg("mg-road", "airport-t1", "cab", 34.5, 62.0, 19.0, 1137, 1.2, "Direct Cab via Bellary Rd (MG Rd ↔ T1)")
        add_seg("mg-road", "airport-t2", "cab", 36.0, 66.0, 19.5, 1182, 1.2, "Direct Cab via Bellary Rd (MG Rd ↔ T2)")
        add_seg("koramangala", "airport-t1", "cab", 40.0, 75.0, 22.0, 1299, 1.25, "Direct Cab via Mekhri–Hebbal (Koramangala ↔ T1)")
        add_seg("koramangala", "airport-t2", "cab", 41.5, 79.0, 22.5, 1343, 1.25, "Direct Cab via Mekhri–Hebbal (Koramangala ↔ T2)")
        add_seg("marathahalli", "airport-t1", "cab", 38.0, 68.0, 21.0, 1120, 1.25, "Direct Cab via Budigere Cross (Marathahalli ↔ T1)")
        add_seg("marathahalli", "airport-t2", "cab", 39.5, 72.0, 21.5, 1164, 1.25, "Direct Cab via Budigere Cross (Marathahalli ↔ T2)")
        add_seg("whitefield", "airport-t1", "cab", 37.0, 65.0, 21.0, 1091, 1.25, "Direct Cab via Budigere Cross (Whitefield ↔ T1)")
        add_seg("whitefield", "airport-t2", "cab", 38.5, 69.0, 21.5, 1135, 1.25, "Direct Cab via Budigere Cross (Whitefield ↔ T2)")
        add_seg("electronic-city", "airport-t1", "cab", 55.0, 95.0, 28.0, 1740, 1.3, "Direct Cab via ORR–Hebbal (E-City ↔ T1, incl. ₹120 toll)")
        add_seg("electronic-city", "airport-t2", "cab", 56.5, 99.0, 28.5, 1784, 1.3, "Direct Cab via ORR–Hebbal (E-City ↔ T2, incl. ₹120 toll)")
        add_seg("majestic", "airport-t1", "cab", 34.0, 60.0, 19.0, 1123, 1.2, "Direct Cab via Bellary Rd (Majestic ↔ T1)")
        add_seg("majestic", "airport-t2", "cab", 35.5, 64.0, 19.5, 1167, 1.2, "Direct Cab via Bellary Rd (Majestic ↔ T2)")

        # 4. BMTC Vayu Vajra Airport Buses (verified post-Nov 5, 2026 app fares incl. ~₹35 airport toll)
        add_seg("hebbal", "airport-t1", "bus", 26.5, 48.0, 8.0, 235, 0.65, "BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T1)")
        add_seg("hebbal", "airport-t2", "bus", 28.5, 52.0, 8.5, 235, 0.65, "BMTC Vayu Vajra KIA-9H / All Passing KIA (Hebbal ↔ T2)")
        add_seg("whitefield", "airport-t1", "bus", 40.5, 96.0, 15.5, 360, 0.8, "BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T1)")
        add_seg("whitefield", "airport-t2", "bus", 42.5, 100.0, 16.0, 360, 0.8, "BMTC Vayu Vajra KIA-15 / KIA-6A (Whitefield ITPL ↔ T2)")
        add_seg("mg-road", "airport-t1", "bus", 36.5, 79.0, 13.5, 335, 0.75, "BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T1)")
        add_seg("mg-road", "airport-t2", "bus", 38.5, 84.0, 14.0, 335, 0.75, "BMTC Vayu Vajra KIA-7A (Manipal Centre MG Rd ↔ T2)")
        add_seg("koramangala", "airport-t1", "bus", 45.0, 97.0, 16.5, 340, 0.8, "BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T1)")
        add_seg("koramangala", "airport-t2", "bus", 47.0, 102.0, 17.0, 340, 0.8, "BMTC Vayu Vajra KIA-7A (Koramangala Sony World ↔ T2)")
        add_seg("indiranagar", "airport-t1", "bus", 40.0, 93.0, 14.5, 355, 0.78, "BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T1)")
        add_seg("indiranagar", "airport-t2", "bus", 42.0, 98.0, 15.0, 355, 0.78, "BMTC Vayu Vajra KIA-4 / KIA-4A (Indiranagar ↔ T2)")
        add_seg("hsr-layout", "airport-t1", "bus", 48.0, 105.0, 17.5, 345, 0.85, "BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T1)")
        add_seg("hsr-layout", "airport-t2", "bus", 50.0, 110.0, 18.0, 345, 0.85, "BMTC Vayu Vajra KIA-7A (HSR BDA Complex ↔ T2)")
        add_seg("silk-board", "airport-t1", "bus", 54.5, 100.0, 18.5, 410, 0.85, "BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T1)")
        add_seg("silk-board", "airport-t2", "bus", 56.5, 104.0, 19.0, 410, 0.85, "BMTC Vayu Vajra KIA-8 (Central Silk Board ↔ T2)")
        add_seg("marathahalli", "airport-t1", "bus", 44.5, 79.0, 15.5, 360, 0.82, "BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T1)")
        add_seg("marathahalli", "airport-t2", "bus", 46.5, 83.0, 16.0, 360, 0.82, "BMTC Vayu Vajra KIA-8 (Marathahalli Bridge ↔ T2)")
        add_seg("electronic-city", "airport-t1", "bus", 64.5, 116.0, 21.0, 435, 0.88, "BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T1)")
        add_seg("electronic-city", "airport-t2", "bus", 66.5, 120.0, 22.0, 435, 0.88, "BMTC Vayu Vajra KIA-8 / KIA-8E (Electronic City ↔ T2)")
        add_seg("majestic", "airport-t1", "bus", 33.0, 60.0, 11.5, 335, 0.75, "BMTC Vayu Vajra KIA-9 (Majestic ↔ T1)")
        add_seg("majestic", "airport-t2", "bus", 35.0, 65.0, 12.0, 335, 0.75, "BMTC Vayu Vajra KIA-9 (Majestic ↔ T2)")
        # KIA-14 / KIA-8A direct airport buses for Pink/Yellow Bannerghatta corridor
        add_seg("kalena-agrahara", "airport-t1", "bus", 52.0, 108.0, 18.0, 380, 0.85, "BMTC Vayu Vajra KIA-14 (Kalena Agrahara ↔ T1)")
        add_seg("kalena-agrahara", "airport-t2", "bus", 54.0, 113.0, 19.0, 380, 0.85, "BMTC Vayu Vajra KIA-14 (Kalena Agrahara ↔ T2)")
        add_seg("jayadeva-hospital", "airport-t1", "bus", 46.0, 95.0, 16.5, 355, 0.85, "BMTC Vayu Vajra KIA-14 / KIA-8A (Jayadeva ↔ T1)")
        add_seg("jayadeva-hospital", "airport-t2", "bus", 48.0, 100.0, 17.5, 355, 0.85, "BMTC Vayu Vajra KIA-14 / KIA-8A (Jayadeva ↔ T2)")

        # City BMTC Buses (Non-Airport major corridors + 16 high-impact Dec 27 additions)
        add_seg("electronic-city", "majestic", "bus", 23.5, 68.0, 18.0, 70, 0.95, "BMTC Vajra V-356C / 356C (Electronic City ↔ Majestic)")
        add_seg("silk-board", "majestic", "bus", 14.0, 45.0, 13.0, 50, 0.9, "BMTC 356C / G-3 (Silk Board ↔ Majestic)")
        add_seg("silk-board", "whitefield", "bus", 19.0, 58.0, 16.0, 60, 1.0, "BMTC 500D / 500CA (ORR Silk Board ↔ ITPL)")
        add_seg("hsr-layout", "whitefield", "bus", 17.5, 55.0, 15.0, 55, 0.95, "BMTC 500D / 500CA (HSR ↔ ITPL)")
        add_seg("indiranagar", "whitefield", "bus", 14.8, 45.0, 13.0, 45, 0.9, "BMTC 335E / 500F (Indiranagar ↔ ITPL)")
        add_seg("mg-road", "whitefield", "bus", 19.5, 56.0, 15.0, 55, 0.95, "BMTC 335E (MG Rd ↔ ITPL)")
        add_seg("majestic", "whitefield", "bus", 23.0, 66.0, 17.0, 65, 0.95, "BMTC 335E / 500C (Majestic ↔ ITPL)")
        add_seg("koramangala", "majestic", "bus", 10.5, 36.0, 11.0, 40, 0.9, "BMTC G-4 / 171 (Koramangala ↔ Majestic)")
        add_seg("indiranagar", "mg-road", "bus", 4.2, 18.0, 5.5, 20, 0.85, "BMTC City Bus via CMH Rd / MG Rd")
        add_seg("hebbal", "majestic", "bus", 9.3, 30.0, 9.0, 35, 0.85, "BMTC 284 / 401 (Hebbal ↔ Majestic)")
        # High-impact Dec 27 direct city BMTC / Vajra AC corridors
        add_seg("silk-board", "marathahalli", "bus", 11.5, 34.0, 12.0, 45, 1.0, "BMTC 500D / 500CA / V-500D (Silk Board ↔ Marathahalli)")
        add_seg("hsr-layout", "marathahalli", "bus", 10.5, 31.0, 11.0, 40, 0.95, "BMTC 500D / 500CA / 500A (HSR ↔ Marathahalli)")
        add_seg("marathahalli", "hebbal", "bus", 17.5, 48.0, 14.0, 55, 0.95, "BMTC 500D / V-500D (Marathahalli ↔ Hebbal)")
        add_seg("silk-board", "hebbal", "bus", 29.0, 78.0, 20.0, 70, 0.95, "BMTC 500D / V-500D (Silk Board ↔ Hebbal)")
        add_seg("hsr-layout", "hebbal", "bus", 28.0, 75.0, 19.0, 70, 0.95, "BMTC 500D / 500A (HSR ↔ Hebbal)")
        add_seg("kalena-agrahara", "majestic", "bus", 15.0, 48.0, 13.0, 50, 0.9, "BMTC 365 / 365J / V-365 (Kalena Agrahara ↔ Majestic)")
        add_seg("jayadeva-hospital", "majestic", "bus", 10.5, 36.0, 11.0, 40, 0.9, "BMTC 365 / G-4 / 366 (Jayadeva ↔ Majestic)")
        add_seg("jayadeva-hospital", "silk-board", "bus", 3.0, 12.0, 4.0, 15, 0.95, "BMTC 500D / 500CA / 360 (Jayadeva ↔ Silk Board)")
        add_seg("kalena-agrahara", "jayadeva-hospital", "bus", 6.2, 22.0, 7.0, 25, 0.85, "BMTC 365 / 365J / 366 (Kalena Agrahara ↔ Jayadeva)")
        add_seg("electronic-city", "silk-board", "bus", 9.5, 30.0, 9.5, 35, 0.9, "BMTC 356 / 356C / 356CW / 600F (E-City ↔ Silk Board)")
        add_seg("electronic-city", "koramangala", "bus", 13.0, 42.0, 12.0, 45, 0.9, "BMTC 356CW / 342F (E-City ↔ Koramangala)")
        add_seg("electronic-city", "whitefield", "bus", 26.0, 76.0, 20.0, 70, 0.95, "BMTC 500F / V-500CA (E-City ↔ Whitefield)")
        add_seg("indiranagar", "koramangala", "bus", 5.8, 22.0, 7.0, 25, 0.85, "BMTC 201 / 201R / 201D (Indiranagar ↔ Koramangala)")
        add_seg("indiranagar", "jayadeva-hospital", "bus", 10.5, 36.0, 10.5, 40, 0.9, "BMTC 201 / 201R (Indiranagar ↔ Jayadeva)")
        add_seg("mg-road", "majestic", "bus", 4.8, 18.0, 5.5, 25, 0.85, "BMTC 335E / G-3 / 314 (MG Rd ↔ Majestic)")

        # 5. Walk & Inter-Terminal Shuttle Segments
        add_seg("hsr-layout", "silk-board", "walk", 2.2, 25.0, 3.0, 0, 0.7, "Walk HSR Layout (27th Main) ↔ Silk Board")
        add_seg("airport-t1", "airport-t2", "walk", 0.7, 12.0, 3.0, 0, 0.3, "BLR Free Inter-Terminal Shuttle / Walkway T1 ↔ T2")

        # 6. Seed all 7 days × 24 hourly buckets (Weekday vs Weekend profiles — fixes sparsity!)
        TravelObservation.objects.all().delete()
        rng = np.random.default_rng(42)
        obs_batch = []
        now = timezone.now()
        segments = list(CorridorSegment.objects.all())
        for seg in segments:
            for dow in range(7):
                is_weekend = dow >= 5
                for hour in range(24):
                    bucket = hour * 4
                    tod_mult = _time_of_day_multiplier(hour, is_weekend, seg.mode)
                    mean = seg.base_duration_min * tod_mult
                    std = max(0.5, seg.base_std_min * tod_mult)
                    dur = float(np.clip(rng.normal(mean, std * 0.35), 0.5, 300.0))
                    is_rush = (not is_weekend) and (8 <= hour <= 10 or 17 <= hour <= 20)
                    obs_batch.append(
                        TravelObservation(
                            segment=seg,
                            day_of_week=dow,
                            time_bucket=bucket,
                            rainfall_mm=0.0,
                            event_flag="rush_hour" if is_rush else ("weekend" if is_weekend else ""),
                            observed_duration_min=round(dur, 2),
                            recorded_at=now,
                        )
                    )
        TravelObservation.objects.bulk_create(obs_batch, batch_size=2000)

        # 7. Seed verified December 27, 2026 DisruptionAlerts (long_term_infra 30-day rolling TTL)
        DisruptionAlert.objects.all().delete()
        alerts_data = [
            {
                "title": "ORR Blue Line Phase 2A Trial Runs & Station-Finishing Works",
                "raw_text": "Blue Line Phase 2A (Central Silk Board to KR Puram) began trial runs in late 2026; commercial opening targeted mid-2027. Localized station-finishing works cause moderate ORR delays (1.18x).",
                "source_name": "BMRCL / BTP Phase 2A Update",
                "affected_zones": ["marathahalli", "bellandur", "silk_board"],
                "affected_modes": ["cab", "auto", "bus"],
                "severity_multiplier": 1.18,
                "category": "long_term_infra",
                "summary": "Blue Line Phase 2A trial runs active (commercial opening mid-2027); localized station-finishing bottlenecks along ORR (1.18x).",
                "hours": 720,
            },
            {
                "title": "Ballari Rd Elevated Corridor Works — Cars/Autos (1.20x)",
                "raw_text": "18-month BDA elevated corridor works started 6 Nov 2026 (through mid-2028). One lane barricaded; cars, autos, and two-wheelers remain allowed with moderate delays (1.20x).",
                "source_name": "BDA / BTP Airport Corridor Advisory",
                "affected_zones": ["hebbal"],
                "affected_modes": ["cab", "auto"],
                "severity_multiplier": 1.20,
                "category": "long_term_infra",
                "summary": "18-month elevated corridor works (started 6 Nov 2026); cars & autos allowed with 1-lane barricade delay (1.20x).",
                "hours": 720,
            },
            {
                "title": "Ballari Rd Elevated Corridor — Bus Diversion (1.32x)",
                "raw_text": "KSRTC/private buses and heavy vehicles face diversions along Ballari Rd elevated corridor works (started 6 Nov 2026, through mid-2028).",
                "source_name": "BDA / BMTC Airport Corridor Advisory",
                "affected_zones": ["hebbal"],
                "affected_modes": ["bus"],
                "severity_multiplier": 1.32,
                "category": "long_term_infra",
                "summary": "Bus/heavy vehicle restrictions & diversions along Ballari Rd elevated corridor works (1.32x delay).",
                "hours": 720,
            },
            {
                "title": "Namma Metro Purple, Yellow & Pink Lines Running Normal Schedule",
                "raw_text": "Purple Line, Yellow Line, and Pink Line elevated section (Kalena Agrahara to S.G. Palya/Tavarekere, opened 14 Nov 2026) operating normally; Pink Line underground trials underway.",
                "source_name": "BMRCL Operations",
                "affected_zones": ["whitefield", "indiranagar", "mg_road", "majestic", "silk_board", "electronic_city", "jayadeva_hospital", "kalena_agrahara"],
                "affected_modes": ["metro"],
                "severity_multiplier": 0.95,
                "category": "long_term_infra",
                "summary": "Purple, Yellow, and Pink Line (elevated opened 14 Nov 2026) operating smoothly (0.95x). Underground Pink Line trials underway.",
                "hours": 720,
            },
        ]
        for item in alerts_data:
            DisruptionAlert.objects.create(
                title=item["title"],
                raw_text=item["raw_text"],
                source_name=item["source_name"],
                affected_zones=item["affected_zones"],
                affected_modes=item["affected_modes"],
                severity_multiplier=item["severity_multiplier"],
                category=item["category"],
                summary=item["summary"],
                expires_at=now + timedelta(hours=item["hours"]),
                is_active=True,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {TransitNode.objects.count()} nodes, "
                f"{CorridorSegment.objects.count()} segments, "
                f"{TravelObservation.objects.count()} observations, "
                f"{DisruptionAlert.objects.count()} active alerts."
            )
        )
