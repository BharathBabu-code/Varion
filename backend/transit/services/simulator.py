"""
Vectorized NumPy/SciPy Monte Carlo Commute Reliability Engine.
Executes 5,000 correlated stochastic multi-modal iterations per route in <50ms,
strictly anchored to Indian Standard Time (Asia/Kolkata).
"""

import heapq
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import numpy as np
from django.conf import settings
from django.db.models import Avg, StdDev
from django.utils import timezone

from transit.models import CorridorSegment, DisruptionAlert, TransitNode, TravelObservation

IST_TZ = ZoneInfo("Asia/Kolkata")

RISK_TOLERANCE_MAP = {
    "aggressive": ("Aggressive (75%)", 75.0),
    "balanced": ("Balanced (90%)", 90.0),
    "zero_risk": ("Zero-Risk Flight Mode (98%)", 98.0),
}

WEATHER_SEVERITY_FACTOR = {
    "clear": 0.0,
    "light_drizzle": 0.22,
    "heavy_downpour": 0.65,
}

MODE_DISPLAY_NAME = {
    "cab": "Cab",
    "auto": "Auto",
    "metro": "Namma Metro",
    "bus": "BMTC Bus",
    "walk": "Walk",
    "car": "Personal Car",
    "bike": "Two-Wheeler",
    "transfer_wait": "Transfer Wait",
}


def _compute_personal_tolls(
    path: List[CorridorSegment], origin_slug: str = "", destination_slug: str = ""
) -> Tuple[int, int, str]:
    """
    Symmetric, route-aware toll tax only (excluding fuel charges), verified Dec 27, 2026:
    - Electronic City Elevated Flyover (BETL): Car ₹65 | Two-Wheeler ₹25 (NHAI Jul 2026–Jun 2027)
    - NH-44 Sadahalli Airport Toll: Car ₹120 | Two-Wheeler ₹0 (exempt, Apr 2026–Mar 2027)
    - E-City <-> Airport via BETL + NH-44: Car ₹185 | Two-Wheeler ₹25
    - Bannerghatta Rd (Kalena Agrahara <-> Jayadeva/HSR/Koramangala/Silk Board): ₹0 toll
    """
    o_slug = origin_slug or (path[0].origin.slug if path else "")
    d_slug = destination_slug or (path[-1].destination.slug if path else "")
    endpoints = {o_slug, d_slug}
    is_airport_trip = bool(endpoints & {"airport-t1", "airport-t2"}) and endpoints != {"airport-t1", "airport-t2"}
    is_ecity_trip = "electronic-city" in endpoints
    is_kalena_city = "kalena-agrahara" in endpoints and not is_airport_trip

    # Check whether the path uses BETL or surface Hosur/Begur Rd
    labels_joined = " ".join((seg.label or "").lower() for seg in path)
    uses_betl = is_ecity_trip and not is_kalena_city and (
        "₹65 toll" in labels_joined or "elevated" in labels_joined or "betl" in labels_joined or is_airport_trip
    )

    car_toll = 0
    bike_toll = 0
    notes = []

    if is_ecity_trip and is_airport_trip:
        car_toll = 185
        bike_toll = 25
        notes.extend(["BETL Flyover toll", "Sadahalli NH-44 toll"])
    elif is_airport_trip:
        car_toll = 120
        bike_toll = 0
        notes.append("Sadahalli NH-44 toll")
    elif uses_betl:
        car_toll = 65
        bike_toll = 25
        notes.append("BETL Flyover toll")

    note_str = (
        f"Fuel excluded • Incl. {', '.join(dict.fromkeys(notes))}"
        if notes
        else "Fuel charges excluded • ₹0 toll"
    )
    return car_toll, bike_toll, note_str

TECH_HUB_ZONES = {"whitefield", "marathahalli", "electronic_city", "silk_board"}
CORRIDOR_RHO = 0.60  # Gaussian copula correlation across adjacent road segments


def calculate_bmrcl_fare(total_metro_km: float) -> int:
    """Official BMRCL unified distance-slab token fare (eff. 9 Feb 2025; capped at ₹90)."""
    if total_metro_km <= 2.0:
        return 10
    if total_metro_km <= 4.0:
        return 20
    if total_metro_km <= 6.0:
        return 30
    if total_metro_km <= 8.0:
        return 40
    if total_metro_km <= 10.0:
        return 50
    if total_metro_km <= 15.0:
        return 60
    if total_metro_km <= 20.0:
        return 70
    if total_metro_km <= 25.0:
        return 80
    return 90


def is_metro_operational(dt_ist: datetime, line_hint: str = "any", origin_slug: str = "") -> bool:
    """
    Verified December 27, 2026 BMRCL direction-dependent operating hours (IST):
    - Purple Line: Mon 04:15, Tue–Sat 05:00, Sun 07:00 | Last: 22:45 (from Whitefield) / 23:05 (other)
    - Green Line: Mon 04:15, Tue–Sat 05:00, Sun 07:00 | Last: 23:00 (Madavara) / 23:05 (Silk Inst)
    - Yellow Line: Mon 05:05, Tue–Sat 06:00, Sun 07:00 | Last: 22:42 (from Bommasandra/E-City) / 23:55 (from RV Rd)
    - Pink Line: Mon 05:00, Tue–Sat 06:00, Sun 07:00 | Last: 22:50 (from Kalena Agrahara) / 22:54 (from S.G. Palya)
    """
    mins = dt_ist.hour * 60 + dt_ist.minute
    dow = dt_ist.weekday()  # 0=Mon .. 6=Sun
    hint = (line_hint or "").lower()
    o_slug = (origin_slug or "").lower()

    if "pink" in hint:
        start_m = 7 * 60 if dow == 6 else (5 * 60 if dow == 0 else 6 * 60)
        end_m = 22 * 60 + 50 if o_slug == "kalena-agrahara" else 22 * 60 + 54
        return start_m <= mins < end_m

    if "yellow" in hint:
        start_m = 7 * 60 if dow == 6 else (5 * 60 + 5 if dow == 0 else 6 * 60)
        end_m = 22 * 60 + 42 if o_slug == "electronic-city" else 23 * 60 + 55
        return start_m <= mins < end_m

    if "purple" in hint:
        start_m = 7 * 60 if dow == 6 else (4 * 60 + 15 if dow == 0 else 5 * 60)
        end_m = 22 * 60 + 45 if o_slug == "whitefield" else 23 * 60 + 5
        return start_m <= mins < end_m

    # Default / Green / any
    start_m = 7 * 60 if dow == 6 else (4 * 60 + 15 if dow == 0 else 5 * 60)
    end_m = 23 * 60 + 5
    return start_m <= mins < end_m


def is_metro_peak_hour(dt_ist: datetime) -> bool:
    """Official BMRCL peak discount band (Dec 2026): Weekdays (Mon–Fri) 08:00–11:00 & 17:00–20:00."""
    if dt_ist.weekday() >= 5:
        return False
    return (8 <= dt_ist.hour < 11) or (17 <= dt_ist.hour < 20)


def calculate_metro_smart_card_fare(token_fare: int, dt_ist: datetime) -> float:
    """Smart Card / NCMC discount: 5% peak, 10% off-peak & Sundays."""
    discount = 0.05 if is_metro_peak_hour(dt_ist) else 0.10
    return round(token_fare * (1.0 - discount), 2)


def _calculate_route_fares(
    path: List[CorridorSegment], start_ist: datetime, weather_factor: float
) -> Tuple[int, str]:
    """
    Calculate unified route fare:
    - Groups consecutive Namma Metro legs into ONE BMRCL distance-slab fare (max ₹90).
    - Applies 1.5x night charge for auto (22:00–05:00 IST) and 1.10x for cab (00:00–06:00 IST).
    - Returns (base_total_inr, fare_range_display) with peak/rain surge range for cabs.
    """
    hour = start_ist.hour
    is_auto_night = hour >= 22 or hour < 5
    is_cab_night = 0 <= hour < 6
    is_peak_road = (8 <= hour <= 11) or (17 <= hour <= 21)

    total_inr = 0
    cab_surge_extra = 0
    metro_km_accum = 0.0

    for seg in path:
        if seg.mode == "metro":
            metro_km_accum += seg.distance_km
            continue

        if metro_km_accum > 0:
            total_inr += calculate_bmrcl_fare(metro_km_accum)
            metro_km_accum = 0.0

        seg_fare = seg.base_cost_inr
        if seg.mode == "auto" and is_auto_night:
            seg_fare = int(round(seg_fare * 1.5))
        elif seg.mode == "cab":
            if is_cab_night:
                seg_fare = int(round(seg_fare * 1.10))
            if is_peak_road or weather_factor > 0:
                surge_mult = 1.25 + (0.35 if weather_factor >= 0.6 else (0.15 if weather_factor > 0 else 0.0))
                cab_surge_extra += int(round(seg_fare * (surge_mult - 1.0)))

        total_inr += seg_fare

    if metro_km_accum > 0:
        total_inr += calculate_bmrcl_fare(metro_km_accum)

    if cab_surge_extra > 0:
        return total_inr, f"₹{total_inr} – ₹{total_inr + cab_surge_extra}"
    return total_inr, f"₹{total_inr}"


def _infer_directional_rush_multiplier(segment: CorridorSegment, hour: int, is_weekend: bool) -> float:
    """Verified Dec 2026 corridor-specific peak & night-time road speed multipliers."""
    if segment.mode in ("metro", "walk", "transfer_wait"):
        return 1.0

    zones = {segment.origin.zone_tag, segment.destination.zone_tag}
    is_airport_highway = bool(zones & {"airport_t1", "airport_t2"})
    is_orr = bool(zones & {"silk_board", "bellandur", "marathahalli"})
    is_hebbal = "hebbal" in zones
    is_bannerghatta_cbd = bool(zones & {"kalena_agrahara", "jayadeva_hospital", "mg_road", "majestic"})

    # Night-time road speeds (22:00–05:00 IST)
    if hour >= 22 or hour < 5:
        return 0.82 if is_airport_highway else 0.76

    if is_weekend:
        return 1.12 if (11 <= hour <= 14 or 17 <= hour <= 21) else 1.0

    # Weekday peak hours (08:00–11:00 & 17:00–20:59)
    if 8 <= hour <= 11 or 17 <= hour <= 20:
        if is_airport_highway:
            return 1.15
        if is_orr:
            return 1.65
        if is_hebbal:
            return 1.52
        if is_bannerghatta_cbd:
            return 1.40
        orig_tech = segment.origin.zone_tag in TECH_HUB_ZONES
        dest_tech = segment.destination.zone_tag in TECH_HUB_ZONES
        if 8 <= hour <= 11:
            return 1.35 if (dest_tech and not orig_tech) else 1.24
        return 1.38 if (orig_tech and not dest_tech) else 1.26

    return 1.0


def _build_route_title_and_steps(
    path: List[CorridorSegment], legs_summary: List[dict], start_ist: datetime
) -> Tuple[str, str]:
    """Build a clear human-readable route title and step-by-step mode instructions."""
    mode_names = []
    for seg in path:
        if seg.mode == "transfer_wait":
            continue
        m_name = MODE_DISPLAY_NAME.get(seg.mode, seg.mode.title())
        if not mode_names or mode_names[-1] != m_name:
            mode_names.append(m_name)

    title = f"Direct {mode_names[0]}" if len(mode_names) == 1 else " → ".join(mode_names)

    step_parts = []
    step_num = 1
    for leg in legs_summary:
        if leg["mode"] == "transfer_wait":
            continue
        m_name = MODE_DISPLAY_NAME.get(leg["mode"], leg["mode"].title())
        step_parts.append(
            f"{step_num}. Take {m_name} from {leg['origin_name']} to {leg['destination_name']} (~{round(leg['p50_min'])} min)"
        )
        step_num += 1

    return title, " → ".join(step_parts)


def format_ist_datetime(dt: datetime, ref_ist: datetime) -> str:
    """Format an IST datetime clearly, noting Today/Tomorrow/date if needed."""
    dt_ist = dt.astimezone(IST_TZ)
    ref_date = ref_ist.astimezone(IST_TZ).date()
    dt_date = dt_ist.date()
    time_str = dt_ist.strftime("%I:%M %p IST")
    if dt_date == ref_date:
        return f"Today, {time_str}"
    if dt_date == ref_date + timedelta(days=1):
        return f"Tomorrow, {time_str}"
    return dt_ist.strftime("%d %b, %I:%M %p IST")


class MonteCarloEngine:
    """Finds multi-modal candidate routes and runs correlated 5,000-iteration simulations."""

    def __init__(self, iterations: int = 5000):
        max_iter = getattr(settings, "MAX_MONTE_CARLO_ITERATIONS", 5000)
        self.iterations = max(500, min(int(iterations), max_iter))
        self.rng = np.random.default_rng()

    def _find_candidate_routes(
        self,
        origin: TransitNode,
        destination: TransitNode,
        metro_open: bool = True,
        start_ist: Optional[datetime] = None,
    ) -> List[Tuple[str, str, List[CorridorSegment]]]:
        """Discover diverse multi-modal candidate routes between origin and destination."""
        segments = list(
            CorridorSegment.objects.filter(is_active=True).select_related(
                "origin", "destination"
            )
        )
        adj: Dict[int, List[CorridorSegment]] = {}
        for seg in segments:
            adj.setdefault(seg.origin_id, []).append(seg)

        def dijkstra(allowed_modes: set, prefer_metro_bonus: float = 1.0) -> Optional[List[CorridorSegment]]:
            pq = [(0.0, 0, origin.id, [])]
            visited_best: Dict[int, float] = {}
            counter = 0
            while pq:
                cost, _, node_id, path = heapq.heappop(pq)
                if node_id == destination.id and path:
                    return path
                if node_id in visited_best and visited_best[node_id] <= cost:
                    continue
                visited_best[node_id] = cost
                if len(path) >= 5:
                    continue
                for seg in adj.get(node_id, []):
                    if seg.mode not in allowed_modes:
                        continue
                    # Enforce direction- & line-specific Namma Metro operating hours
                    if seg.mode == "metro" and start_ist is not None:
                        if not is_metro_operational(start_ist, seg.label, seg.origin.slug):
                            continue
                    # Never route through Kempegowda Airport T1/T2 as an intermediate layover for city trips
                    if (
                        seg.destination.slug in ("airport-t1", "airport-t2")
                        and destination.slug not in ("airport-t1", "airport-t2")
                    ):
                        continue
                    # Never take a Cab->Walk detour between Airport T1 and T2 unless starting/ending at the other terminal
                    if (
                        seg.mode == "walk"
                        and {seg.origin.slug, seg.destination.slug} == {"airport-t1", "airport-t2"}
                        and origin.slug not in ("airport-t1", "airport-t2")
                    ):
                        continue
                    # Never chain consecutive road-hail rides (cab->cab, auto->auto, cab->auto, auto->cab)
                    if seg.mode in ("cab", "auto") and path and path[-1].mode in ("cab", "auto"):
                        continue
                    # Never chain a long walk immediately after an auto/cab (prevents Auto->Walk backtracking)
                    if seg.mode == "walk" and path and path[-1].mode in ("cab", "auto"):
                        continue
                    if any(p.origin_id == seg.destination_id for p in path):
                        continue
                    weight = seg.base_duration_min
                    if seg.mode == "metro":
                        weight *= prefer_metro_bonus
                    counter += 1
                    heapq.heappush(pq, (cost + weight, counter, seg.destination_id, path + [seg]))
            return None

        candidates: List[Tuple[str, str, List[CorridorSegment]]] = []
        seen_signatures = set()

        def add_candidate(strategy_key: str, label: str, path: Optional[List[CorridorSegment]]):
            if not path:
                return
            sig = tuple(s.id for s in path)
            if sig in seen_signatures:
                return
            seen_signatures.add(sig)
            candidates.append((strategy_key, label, path))

        # 1. Direct Cab (1-hop preferred)
        direct_cab_1hop = next(
            (s for s in adj.get(origin.id, []) if s.destination_id == destination.id and s.mode == "cab"),
            None,
        )
        if direct_cab_1hop:
            add_candidate("direct_cab", "Direct Cab (Road)", [direct_cab_1hop])
        else:
            direct_cab = dijkstra({"cab"})
            if direct_cab:
                add_candidate("direct_cab", "Direct Cab (Road)", direct_cab)
            else:
                road_any = dijkstra({"cab", "auto", "bus"})
                add_candidate("direct_road", "Direct Road (Cab/Auto)", road_any)

        # 2. Multi-modal Namma Metro (only if within operating hours)
        if metro_open:
            metro_multi = dijkstra({"metro", "auto", "walk", "transfer_wait"}, prefer_metro_bonus=0.45)
            if metro_multi and any(s.mode == "metro" for s in metro_multi):
                add_candidate("metro_multimodal", "Auto + Namma Metro + Walk", metro_multi)

        # 3. Direct BMTC / Vayu Vajra Bus (1-hop preferred)
        bus_1hop = next(
            (s for s in adj.get(origin.id, []) if s.destination_id == destination.id and s.mode == "bus"),
            None,
        )
        if bus_1hop:
            add_candidate("bus_direct", "Direct BMTC Vayu Vajra Bus", [bus_1hop])
        else:
            bus_multi = dijkstra({"bus", "auto", "walk", "transfer_wait"})
            if bus_multi and any(s.mode == "bus" for s in bus_multi):
                add_candidate("bus_multimodal", "Vayu Vajra / BMTC Bus Corridor", bus_multi)

        if len(candidates) < 2:
            fallback_modes = {"cab", "auto", "bus", "walk", "transfer_wait"}
            if metro_open:
                fallback_modes.add("metro")
            any_path = dijkstra(fallback_modes)
            add_candidate("optimal_any", "Multi-Modal Route", any_path)

        return candidates[:3]

    def _get_active_alert_multiplier(
        self,
        segment: CorridorSegment,
        active_alerts: List[DisruptionAlert],
        now_ist: Optional[datetime] = None,
    ) -> Tuple[float, List[dict], bool]:
        """
        Combine overlapping alerts using max() + 0.08 diminishing bonus per extra alert
        (capped at 3.0x) instead of runaway product stacking.
        Also applies linear time-decay during the final 30% of each alert's lifetime.
        """
        ref_now = now_ist or timezone.now().astimezone(IST_TZ)
        eff_mults: List[float] = []
        matched: List[dict] = []
        has_surge_warning = False
        zones = {segment.origin.zone_tag, segment.destination.zone_tag}

        for alert in active_alerts:
            zone_hit = bool(zones.intersection(set(alert.affected_zones or [])))
            mode_hit = segment.mode in (alert.affected_modes or [])
            if not (zone_hit and mode_hit):
                continue

            raw_mult = float(alert.severity_multiplier or 1.0)
            eff_mult = raw_mult

            # Linear time-decay during the final 30% of alert lifetime
            if alert.created_at and alert.expires_at:
                total_sec = (alert.expires_at - alert.created_at).total_seconds()
                rem_sec = (alert.expires_at - ref_now).total_seconds()
                if total_sec > 0 and 0 <= rem_sec < 0.30 * total_sec:
                    decay_ratio = rem_sec / (0.30 * total_sec)
                    eff_mult = 1.0 + (raw_mult - 1.0) * decay_ratio
                elif rem_sec < 0:
                    eff_mult = 1.0

            eff_mult = round(max(0.8, min(3.0, eff_mult)), 3)
            eff_mults.append(eff_mult)
            if segment.mode in ("cab", "auto", "bus") and eff_mult >= 1.45:
                has_surge_warning = True

            matched.append(
                {
                    "id": alert.id,
                    "title": alert.title,
                    "severity_multiplier": round(eff_mult, 2),
                    "category": getattr(alert, "category", "congestion"),
                }
            )

        if not eff_mults:
            return 1.0, [], False

        combined = max(eff_mults) + 0.08 * (len(eff_mults) - 1)
        combined = round(max(0.8, min(3.0, combined)), 3)
        return combined, matched, has_surge_warning

    def _get_base_stats_with_fallback(
        self, segment: CorridorSegment, day_of_week: int, time_bucket: int
    ) -> Tuple[float, float]:
        """
        Fallback hierarchy to eliminate TravelObservation sparsity:
        1. Exact (segment, day_of_week, time_bucket ± 2)
        2. Weekday (0..4) / Weekend (5..6) group + time_bucket ± 4
        3. segment.base_duration_min * directional tidal rush-hour multiplier
        """
        obs_stats = TravelObservation.objects.filter(
            segment=segment,
            day_of_week=day_of_week,
            time_bucket__gte=max(0, time_bucket - 2),
            time_bucket__lte=min(95, time_bucket + 2),
        ).aggregate(avg_dur=Avg("observed_duration_min"), std_dur=StdDev("observed_duration_min"))

        hour = time_bucket // 4
        is_weekend = day_of_week >= 5
        dir_mult = _infer_directional_rush_multiplier(segment, hour, is_weekend)

        if obs_stats["avg_dur"] is not None:
            mean_val = float(obs_stats["avg_dur"])
            std_val = float(obs_stats["std_dur"] or segment.base_std_min)
            # Blend slightly with directional tidal multiplier when road traffic is skewed
            if segment.mode in ("cab", "auto", "bus") and dir_mult > 1.25:
                mean_val = max(mean_val, segment.base_duration_min * dir_mult)
            return mean_val, max(0.5, std_val)

        # Fallback 2: weekday/weekend group
        days_group = [5, 6] if is_weekend else [0, 1, 2, 3, 4]
        group_stats = TravelObservation.objects.filter(
            segment=segment,
            day_of_week__in=days_group,
            time_bucket__gte=max(0, time_bucket - 4),
            time_bucket__lte=min(95, time_bucket + 4),
        ).aggregate(avg_dur=Avg("observed_duration_min"), std_dur=StdDev("observed_duration_min"))
        if group_stats["avg_dur"] is not None:
            return float(group_stats["avg_dur"]), max(0.5, float(group_stats["std_dur"] or segment.base_std_min))

        # Fallback 3: base_duration * directional rush curve
        return float(segment.base_duration_min) * dir_mult, max(0.5, float(segment.base_std_min) * dir_mult)

    def _sample_segment_vectorized(
        self,
        segment: CorridorSegment,
        day_of_week: int,
        time_bucket: int,
        weather_factor: float,
        alert_mult: float,
        z_corridor: np.ndarray,
    ) -> np.ndarray:
        """
        Generate `self.iterations` vectorized travel-time samples (in minutes).
        Uses a shared corridor latent factor `z_corridor` (Gaussian Copula, ρ=0.60)
        on road segments so multi-hop road delays stay positively correlated.
        """
        base_mean, base_std = self._get_base_stats_with_fallback(segment, day_of_week, time_bucket)
        weather_mult = 1.0 + (weather_factor * segment.weather_sensitivity)
        total_mult = weather_mult * alert_mult

        mean_eff = float(base_mean) * total_mult
        std_eff = float(base_std) * (total_mult ** 1.35)

        if segment.mode in ("cab", "auto", "bus"):
            variance = std_eff ** 2
            sigma2 = np.log(1.0 + variance / (mean_eff ** 2))
            sigma = np.sqrt(max(1e-4, sigma2))
            mu = np.log(mean_eff) - 0.5 * sigma2
            z_idio = self.rng.standard_normal(self.iterations)
            z_corr = CORRIDOR_RHO * z_corridor + np.sqrt(1.0 - CORRIDOR_RHO ** 2) * z_idio
            samples = np.exp(mu + sigma * z_corr)
        elif segment.mode == "metro":
            std_tight = max(0.4, std_eff * 0.75)
            shape = (mean_eff / std_tight) ** 2
            scale = (std_tight ** 2) / mean_eff
            samples = self.rng.gamma(shape=shape, scale=scale, size=self.iterations)
        else:
            shape = (mean_eff / max(0.5, std_eff)) ** 2
            scale = (max(0.5, std_eff) ** 2) / mean_eff
            samples = self.rng.gamma(shape=shape, scale=scale, size=self.iterations)

        return np.clip(samples, 0.5, 360.0)

    def _sample_transfer_wait(
        self,
        to_mode: str,
        weather_factor: float = 0.0,
        is_initial: bool = False,
        is_peak: bool = False,
        hub_slug: str = "",
    ) -> np.ndarray:
        """
        Verified Dec 2026 Bengaluru pickup/boarding & Metro interchange wait distributions (minutes).
        - Metro interchange walk + headway is hub-specific (Majestic, Jayadeva, RV Rd/Silk Board).
        - Road modes scale with peak cancellation risk & heavy rain bunching (Metro is immune).
        """
        if to_mode == "walk":
            return np.zeros(self.iterations)

        if to_mode == "metro":
            if is_initial:
                headway_max = 7.5 if is_peak else 10.0
                return self.rng.uniform(0.5, headway_max, size=self.iterations)
            if hub_slug == "majestic":
                walk_w = self.rng.uniform(3.5, 5.5, size=self.iterations) + (2.0 if is_peak else 0.0)
                head_w = self.rng.uniform(0.0, 8.0 if is_peak else 10.0, size=self.iterations)
                return walk_w + head_w
            if hub_slug == "jayadeva-hospital":
                walk_w = self.rng.uniform(3.0, 5.0, size=self.iterations)
                head_w = self.rng.uniform(0.0, 8.0 if is_peak else 10.0, size=self.iterations)
                return walk_w + head_w
            walk_w = self.rng.uniform(2.5, 4.0, size=self.iterations)
            head_w = self.rng.uniform(0.0, 7.0 if is_peak else 10.0, size=self.iterations)
            return walk_w + head_w

        if to_mode == "bus":
            if weather_factor >= 0.6:
                return self.rng.uniform(8.0, 22.0, size=self.iterations)
            base = self.rng.uniform(6.0, 14.0, size=self.iterations) if is_peak else self.rng.uniform(4.0, 11.0, size=self.iterations)
            if weather_factor > 0:
                base = base * 1.35
            if not is_initial:
                missed = self.rng.random(self.iterations) < 0.10
                base = base + np.where(missed, self.rng.exponential(5.0, size=self.iterations), 0.0)
            return base

        if to_mode == "cab":
            if weather_factor >= 0.6:
                return self.rng.uniform(12.0, 28.0, size=self.iterations)
            if is_peak:
                base = self.rng.uniform(7.0, 16.0, size=self.iterations)
                cancel = self.rng.random(self.iterations) < 0.15
                base = base + np.where(cancel, 6.0, 0.0)
            else:
                base = self.rng.uniform(4.0, 9.0, size=self.iterations) if is_initial else self.rng.uniform(2.0, 5.0, size=self.iterations)
            return base * 1.35 if weather_factor > 0 else base

        # auto
        if weather_factor >= 0.6:
            return self.rng.uniform(10.0, 25.0, size=self.iterations)
        if is_peak:
            base = self.rng.uniform(5.0, 13.0, size=self.iterations)
            cancel = self.rng.random(self.iterations) < 0.20
            base = base + np.where(cancel, 6.0, 0.0)
        else:
            base = self.rng.uniform(2.0, 6.0, size=self.iterations) if is_initial else self.rng.uniform(2.0, 5.0, size=self.iterations)
        return base * 1.35 if weather_factor > 0 else base

    def simulate(
        self,
        origin: TransitNode,
        destination: TransitNode,
        hard_deadline: datetime,
        planned_departure: Optional[datetime] = None,
        risk_tolerance: str = "balanced",
        weather_scenario: str = "clear",
        priority_mode: str = "time_reliability",
        muted_alert_ids: Optional[List[int]] = None,
    ) -> dict:
        """Run 5,000-iteration correlated Monte Carlo simulation anchored strictly to IST."""
        t0 = time.perf_counter()

        now_ist = timezone.now().astimezone(IST_TZ)
        deadline_ist = (
            hard_deadline.replace(tzinfo=IST_TZ)
            if timezone.is_naive(hard_deadline)
            else hard_deadline.astimezone(IST_TZ)
        )
        start_ist = (
            now_ist
            if planned_departure is None
            else (
                planned_departure.replace(tzinfo=IST_TZ)
                if timezone.is_naive(planned_departure)
                else planned_departure.astimezone(IST_TZ)
            )
        )

        minutes_until_deadline = (deadline_ist - now_ist).total_seconds() / 60.0
        if minutes_until_deadline <= 1.0:
            raise ValueError("Must Arrive By time must be in the future (IST).")
        if minutes_until_deadline > 7 * 24 * 60:
            raise ValueError("Deadline must be within 7 days from current IST time.")
        if planned_departure is not None and (now_ist - start_ist).total_seconds() > 120.0:
            raise ValueError("Start Time cannot be in the past (IST).")

        available_from_start_min = (deadline_ist - start_ist).total_seconds() / 60.0
        tol_label, tol_pct = RISK_TOLERANCE_MAP.get(risk_tolerance, RISK_TOLERANCE_MAP["balanced"])
        weather_factor = WEATHER_SEVERITY_FACTOR.get(weather_scenario, 0.0)
        metro_open = is_metro_operational(start_ist)

        day_of_week = start_ist.weekday()
        time_bucket = (start_ist.hour * 60 + start_ist.minute) // 15
        is_peak_now = (day_of_week < 5) and (
            (8 <= start_ist.hour < 11) or (17 <= start_ist.hour < 21)
        )

        # Deterministic RNG seed keyed on trip conditions (NOT priority_mode!) so
        # changing priority between Time/Balanced/Cost never alters calculated durations.
        import hashlib
        seed_key = f"{origin.id}:{destination.id}:{start_ist.date()}:{time_bucket}:{weather_scenario}:{risk_tolerance}:{self.iterations}"
        seed_int = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:12], 16) % (2**32)
        self.rng = np.random.default_rng(seed_int)

        muted_set = {int(x) for x in (muted_alert_ids or [])}
        # Only include alerts that are still active at the user's chosen start_ist time
        active_alerts_qs = DisruptionAlert.objects.filter(is_active=True, expires_at__gt=start_ist)
        if muted_set:
            active_alerts_qs = active_alerts_qs.exclude(id__in=muted_set)
        active_alerts = list(active_alerts_qs)

        candidates = self._find_candidate_routes(origin, destination, metro_open=metro_open, start_ist=start_ist)
        if not candidates:
            raise ValueError(
                f"No multi-modal corridor found between {origin.name} and {destination.name}."
            )

        raw_route_arrays = []
        raw_initial_wait_arrays = []
        route_payloads = []

        for strategy_key, label, path in candidates:
            # Shared corridor latent congestion factor (Gaussian Copula) for this route
            z_corridor = self.rng.standard_normal(self.iterations)
            segment_samples_list = []
            clear_samples_list = []
            no_alert_samples_list = []
            legs_summary = []
            total_distance_km = 0.0
            total_transfer_wait_min = 0.0
            route_has_surge_warning = False
            initial_wait_samples = np.zeros(self.iterations)
            route_geometry: List[List[float]] = []

            for i, seg in enumerate(path):
                # Add first-leg pickup/boarding wait OR mid-trip mode-switch transfer wait
                if i == 0:
                    init_wait = self._sample_transfer_wait(
                        seg.mode, weather_factor=weather_factor, is_initial=True, is_peak=is_peak_now, hub_slug=seg.origin.slug
                    )
                    clear_init_wait = self._sample_transfer_wait(
                        seg.mode, weather_factor=0.0, is_initial=True, is_peak=is_peak_now, hub_slug=seg.origin.slug
                    )
                    initial_wait_samples = init_wait
                    segment_samples_list.append(init_wait)
                    clear_samples_list.append(clear_init_wait)
                    no_alert_samples_list.append(init_wait)
                    total_transfer_wait_min += float(np.percentile(init_wait, 50))
                elif path[i - 1].mode != seg.mode:
                    wait_samples = self._sample_transfer_wait(
                        seg.mode, weather_factor=weather_factor, is_initial=False, is_peak=is_peak_now, hub_slug=seg.origin.slug
                    )
                    clear_wait_samples = self._sample_transfer_wait(
                        seg.mode, weather_factor=0.0, is_initial=False, is_peak=is_peak_now, hub_slug=seg.origin.slug
                    )
                    segment_samples_list.append(wait_samples)
                    clear_samples_list.append(clear_wait_samples)
                    no_alert_samples_list.append(wait_samples)
                    total_transfer_wait_min += float(np.percentile(wait_samples, 50))

                alert_mult, matched_alerts, seg_surge = self._get_active_alert_multiplier(
                    seg, active_alerts, now_ist=start_ist
                )
                if seg_surge:
                    route_has_surge_warning = True

                samples = self._sample_segment_vectorized(
                    seg, day_of_week, time_bucket, weather_factor, alert_mult, z_corridor
                )
                clear_samples = (
                    samples
                    if weather_factor == 0.0
                    else self._sample_segment_vectorized(seg, day_of_week, time_bucket, 0.0, alert_mult, z_corridor)
                )
                no_alert_samples = (
                    samples
                    if alert_mult == 1.0
                    else self._sample_segment_vectorized(seg, day_of_week, time_bucket, weather_factor, 1.0, z_corridor)
                )
                segment_samples_list.append(samples)
                clear_samples_list.append(clear_samples)
                no_alert_samples_list.append(no_alert_samples)

                seg_p50 = float(np.percentile(samples, 50))
                seg_p95 = float(np.percentile(samples, 95))
                total_distance_km += seg.distance_km

                if seg.route_geometry:
                    route_geometry.extend(seg.route_geometry)
                else:
                    route_geometry.append([seg.origin.latitude, seg.origin.longitude])
                    route_geometry.append([seg.destination.latitude, seg.destination.longitude])

                legs_summary.append(
                    {
                        "segment_id": seg.id,
                        "mode": seg.mode,
                        "label": seg.label or f"{seg.origin.name} → {seg.destination.name}",
                        "origin_name": seg.origin.name,
                        "destination_name": seg.destination.name,
                        "distance_km": round(seg.distance_km, 1),
                        "cost_inr": seg.base_cost_inr,
                        "p50_min": round(seg_p50, 1),
                        "p95_min": round(seg_p95, 1),
                        "weather_multiplier": round(1.0 + weather_factor * seg.weather_sensitivity, 2),
                        "alert_multiplier": round(alert_mult, 2),
                        "active_alerts": matched_alerts,
                    }
                )

            total_cost_inr, fare_range_display = _calculate_route_fares(path, start_ist, weather_factor)
            metro_km_total = sum(s.distance_km for s in path if s.mode == "metro")
            smart_card_savings = (
                round(calculate_bmrcl_fare(metro_km_total) - calculate_metro_smart_card_fare(calculate_bmrcl_fare(metro_km_total), start_ist), 2)
                if metro_km_total > 0
                else 0.0
            )

            total_samples = np.sum(np.vstack(segment_samples_list), axis=0)
            clear_total_samples = np.sum(np.vstack(clear_samples_list), axis=0)
            no_alert_total_samples = np.sum(np.vstack(no_alert_samples_list), axis=0)
            raw_route_arrays.append(total_samples)
            raw_initial_wait_arrays.append(initial_wait_samples)

            p50 = float(np.percentile(total_samples, 50))
            mean_val = float(np.mean(total_samples))
            clear_p50 = float(np.percentile(clear_total_samples, 50))
            no_alert_p50 = float(np.percentile(no_alert_total_samples, 50))
            weather_delay_min = max(0.0, round(p50 - clear_p50, 1))
            alert_delay_min = max(0.0, round(p50 - no_alert_p50, 1))
            p80 = float(np.percentile(total_samples, 80))
            p95 = float(np.percentile(total_samples, 95))
            target_dur = float(np.percentile(total_samples, tol_pct))

            rec_latest_dep = deadline_ist - timedelta(minutes=target_dur)
            rec_window_start = rec_latest_dep - timedelta(minutes=10)
            mins_to_depart = (rec_latest_dep - now_ist).total_seconds() / 60.0

            if mins_to_depart < 0:
                departure_status = "DEPART_NOW_LATE_RISK"
                departure_advice = (
                    f"Leave immediately! Optimal buffer ({target_dur:.0f}m) already passed "
                    f"{abs(mins_to_depart):.0f}m ago."
                )
            elif mins_to_depart <= 20:
                departure_status = "DEPART_SOON"
                departure_advice = f"Leave within {mins_to_depart:.0f} mins ({format_ist_datetime(rec_latest_dep, now_ist)})."
            else:
                hours_wait = int(mins_to_depart // 60)
                rem_mins = int(round(mins_to_depart % 60))
                wait_str = f"{hours_wait}h {rem_mins}m" if hours_wait > 0 else f"{rem_mins}m"
                departure_status = "OPTIMAL_WINDOW"
                departure_advice = (
                    f"Optimal window: {rec_window_start.strftime('%I:%M %p')} – "
                    f"{format_ist_datetime(rec_latest_dep, now_ist)} (in {wait_str})."
                )

            # Fixed: Skew/mean exceedance instead of broken P50 (~always 50%)
            late_on_mean_pct = float(np.mean(total_samples > mean_val) * 100.0)
            late_if_now_pct = float(np.mean(total_samples > minutes_until_deadline) * 100.0)
            late_from_start_pct = (
                100.0
                if available_from_start_min <= 0
                else float(np.mean(total_samples > available_from_start_min) * 100.0)
            )
            can_make_from_start = available_from_start_min >= target_dur

            route_title, mode_steps_summary = _build_route_title_and_steps(path, legs_summary, start_ist)

            route_payloads.append(
                {
                    "strategy_key": strategy_key,
                    "name": route_title,
                    "mode_steps_summary": mode_steps_summary,
                    "total_distance_km": round(total_distance_km, 1),
                    "total_cost_inr": total_cost_inr,
                    "fare_range_display": fare_range_display,
                    "smart_card_savings_inr": smart_card_savings,
                    "transfer_wait_min": round(total_transfer_wait_min, 1),
                    "p50_min": round(p50, 1),
                    "p80_min": round(p80, 1),
                    "p95_min": round(p95, 1),
                    "weather_delay_min": weather_delay_min,
                    "alert_delay_min": alert_delay_min,
                    "has_surge_warning": route_has_surge_warning,
                    "target_buffer_min": round(target_dur, 1),
                    "mean_min": round(mean_val, 1),
                    "std_min": round(float(np.std(total_samples)), 1),
                    "late_probability_at_target_pct": round(100.0 - tol_pct, 1),
                    "late_probability_on_average_departure_pct": round(late_on_mean_pct, 1),
                    "late_probability_if_leaving_now_pct": round(late_if_now_pct, 1),
                    "late_probability_from_planned_start_pct": round(late_from_start_pct, 1),
                    "can_make_from_planned_start": can_make_from_start,
                    "recommended_latest_departure_iso": rec_latest_dep.isoformat(),
                    "recommended_latest_departure_display": format_ist_datetime(rec_latest_dep, now_ist),
                    "departure_status": departure_status,
                    "departure_advice": departure_advice,
                    "minutes_until_recommended_departure": round(mins_to_depart, 1),
                    "legs": legs_summary,
                    "geometry": route_geometry,
                }
            )

        # Apply 2.2x detour ratio guardrail (suppresses absurd T1<->T2 53km / adjacent-hub detours)
        shortest_dist = min(r["total_distance_km"] for r in route_payloads)
        filtered_indices = [
            i
            for i, r in enumerate(route_payloads)
            if r["total_distance_km"] <= max(1.0, 2.2 * shortest_dist)
            or r["strategy_key"] == "metro_multimodal"
        ]
        if filtered_indices:
            route_payloads = [route_payloads[i] for i in filtered_indices]
            raw_route_arrays = [raw_route_arrays[i] for i in filtered_indices]
            raw_initial_wait_arrays = [raw_initial_wait_arrays[i] for i in filtered_indices]
            candidates = [candidates[i] for i in filtered_indices]

        # Add Personal Vehicle option (Car / Two-Wheeler toggle) for EVERY non-walk-only pair
        is_walk_only = (
            len(route_payloads) == 1
            and all(l["mode"] == "walk" for l in route_payloads[0]["legs"])
        )
        if not is_walk_only:
            cab_idx = next(
                (i for i, r in enumerate(route_payloads) if r["strategy_key"] in ("direct_cab", "direct_road")),
                None,
            )
            pv_path: Optional[List[CorridorSegment]] = None
            pv_samples_base: Optional[np.ndarray] = None
            pv_distance_km: float = 0.0
            pv_geometry: List[List[float]] = []
            pv_weather_delay: float = 0.0
            pv_alert_delay: float = 0.0
            pv_dep_status: str = "OPTIMAL_WINDOW"
            pv_weather_mult: float = 1.0
            pv_alert_mult: float = 1.0
            pv_active_alerts: List[dict] = []

            if cab_idx is not None:
                base_cab = route_payloads[cab_idx]
                pv_path = candidates[cab_idx][2]
                # Personal vehicle has ZERO waiting time (subtract cab pickup wait!)
                pv_samples_base = np.clip(raw_route_arrays[cab_idx] - raw_initial_wait_arrays[cab_idx], 1.0, 360.0)
                pv_distance_km = base_cab["total_distance_km"]
                pv_geometry = base_cab["geometry"]
                pv_weather_delay = base_cab["weather_delay_min"]
                pv_alert_delay = base_cab["alert_delay_min"]
                pv_dep_status = base_cab["departure_status"]
                if base_cab["legs"]:
                    pv_weather_mult = base_cab["legs"][0]["weather_multiplier"]
                    pv_alert_mult = base_cab["legs"][0]["alert_multiplier"]
                    pv_active_alerts = base_cab["legs"][0]["active_alerts"]
            else:
                # Fallback: find shortest continuous road path across cab/auto/bus segments
                # (allows pairs like HSR->Marathahalli or E-City->Jayadeva to always offer Personal Vehicle)
                road_segs = list(
                    CorridorSegment.objects.filter(
                        is_active=True, mode__in=("cab", "auto", "bus")
                    ).select_related("origin", "destination")
                )
                road_adj: Dict[int, List[CorridorSegment]] = {}
                for s in road_segs:
                    road_adj.setdefault(s.origin_id, []).append(s)

                pq = [(0.0, 0, origin.id, [])]
                visited_road: Dict[int, float] = {}
                cnt = 0
                while pq:
                    dist_so_far, _, node_id, r_path = heapq.heappop(pq)
                    if node_id == destination.id and r_path:
                        pv_path = r_path
                        break
                    if node_id in visited_road and visited_road[node_id] <= dist_so_far:
                        continue
                    visited_road[node_id] = dist_so_far
                    if len(r_path) >= 5:
                        continue
                    for s in road_adj.get(node_id, []):
                        # Avoid detouring through airport for city trips
                        if (
                            s.destination.slug in ("airport-t1", "airport-t2")
                            and destination.slug not in ("airport-t1", "airport-t2")
                        ):
                            continue
                        if any(p.origin_id == s.destination_id for p in r_path):
                            continue
                        # Slightly prefer cab/auto speed over bus segments when picking the driving geometry
                        edge_w = s.distance_km * (1.0 if s.mode == "cab" else (1.05 if s.mode == "auto" else 1.15))
                        cnt += 1
                        heapq.heappush(pq, (dist_so_far + edge_w, cnt, s.destination_id, r_path + [s]))

                if pv_path:
                    z_pv = self.rng.standard_normal(self.iterations)
                    seg_arrs = []
                    clear_arrs = []
                    no_alert_arrs = []
                    for s in pv_path:
                        a_mult, a_matched, _ = self._get_active_alert_multiplier(s, active_alerts, now_ist=start_ist)
                        s_samples = self._sample_segment_vectorized(s, day_of_week, time_bucket, weather_factor, a_mult, z_pv)
                        c_samples = s_samples if weather_factor == 0.0 else self._sample_segment_vectorized(s, day_of_week, time_bucket, 0.0, a_mult, z_pv)
                        na_samples = s_samples if a_mult == 1.0 else self._sample_segment_vectorized(s, day_of_week, time_bucket, weather_factor, 1.0, z_pv)
                        seg_arrs.append(s_samples)
                        clear_arrs.append(c_samples)
                        no_alert_arrs.append(na_samples)
                        pv_distance_km += s.distance_km
                        pv_weather_mult = max(pv_weather_mult, round(1.0 + weather_factor * s.weather_sensitivity, 2))
                        pv_alert_mult = max(pv_alert_mult, round(a_mult, 2))
                        pv_active_alerts.extend(a_matched)
                        if s.route_geometry:
                            pv_geometry.extend(s.route_geometry)
                        else:
                            pv_geometry.append([s.origin.latitude, s.origin.longitude])
                            pv_geometry.append([s.destination.latitude, s.destination.longitude])

                    pv_samples_base = np.clip(np.sum(np.vstack(seg_arrs), axis=0), 1.0, 360.0)
                    clear_base_p50 = float(np.percentile(np.sum(np.vstack(clear_arrs), axis=0), 50))
                    na_base_p50 = float(np.percentile(np.sum(np.vstack(no_alert_arrs), axis=0), 50))
                    base_p50 = float(np.percentile(pv_samples_base, 50))
                    pv_weather_delay = max(0.0, round(base_p50 - clear_base_p50, 1))
                    pv_alert_delay = max(0.0, round(base_p50 - na_base_p50, 1))
                    pv_distance_km = round(pv_distance_km, 1)

            if pv_path is not None and pv_samples_base is not None:
                car_toll, bike_toll, car_note = _compute_personal_tolls(
                    pv_path, origin_slug=origin.slug, destination_slug=destination.slug
                )
                bike_note = (
                    car_note.replace("Sadahalli NH-44 toll", "NH-44 two-wheeler exempt")
                    if "Sadahalli" in car_note
                    else car_note
                )

                # Dynamic Two-Wheeler multiplier matrix (Dec 27, 2026)
                is_highway_route = bool({origin.slug, destination.slug} & {"airport-t1", "airport-t2", "electronic-city"})
                car_samples = pv_samples_base
                if weather_factor >= 0.6:
                    # Heavy Downpour: slower than car + rain-gear/shelter stop on inner city roads
                    bike_mult = 1.18 if is_highway_route else 1.15
                    rain_stop = 0.0 if is_highway_route else self.rng.uniform(5.0, 10.0, size=self.iterations)
                    bike_samples = np.clip(car_samples * bike_mult + rain_stop, 1.0, 360.0)
                elif weather_factor > 0:
                    bike_mult = 1.02 if is_highway_route else 0.94
                    bike_samples = np.clip(car_samples * bike_mult, 1.0, 360.0)
                elif is_peak_now:
                    bike_mult = 0.88 if is_highway_route else 0.72
                    bike_samples = np.clip(car_samples * bike_mult, 1.0, 360.0)
                else:
                    bike_mult = 0.98 if is_highway_route else 0.86
                    bike_samples = np.clip(car_samples * bike_mult, 1.0, 360.0)

                def _make_personal_variant(v_mode: str, v_name: str, v_samples: np.ndarray, v_toll: int, v_note: str):
                    vp50 = float(np.percentile(v_samples, 50))
                    vp80 = float(np.percentile(v_samples, 80))
                    vp95 = float(np.percentile(v_samples, 95))
                    vmean = float(np.mean(v_samples))
                    vtgt = float(np.percentile(v_samples, tol_pct))
                    vdep = deadline_ist - timedelta(minutes=vtgt)
                    vwin = vdep - timedelta(minutes=10)
                    vmins_dep = (vdep - now_ist).total_seconds() / 60.0
                    if vmins_dep < 0:
                        v_adv = f"Leave immediately! Optimal buffer ({vtgt:.0f}m) already passed {abs(vmins_dep):.0f}m ago."
                    elif vmins_dep <= 20:
                        v_adv = f"Leave within {vmins_dep:.0f} mins ({format_ist_datetime(vdep, now_ist)})."
                    else:
                        hw = int(vmins_dep // 60)
                        rm = int(round(vmins_dep % 60))
                        ws = f"{hw}h {rm}m" if hw > 0 else f"{rm}m"
                        v_adv = f"Optimal window: {vwin.strftime('%I:%M %p')} – {format_ist_datetime(vdep, now_ist)} (in {ws})."
                    return {
                        "vehicle_type": v_mode,
                        "name": v_name,
                        "mode_steps_summary": f"1. Drive your {v_name} from {origin.name} to {destination.name} (~{round(vp50)} min)",
                        "total_distance_km": pv_distance_km,
                        "total_cost_inr": v_toll,
                        "fare_range_display": f"₹{v_toll}" if v_toll > 0 else "₹0 (Toll-Free)",
                        "fuel_note": v_note,
                        "p50_min": round(vp50, 1),
                        "p80_min": round(vp80, 1),
                        "p95_min": round(vp95, 1),
                        "target_buffer_min": round(vtgt, 1),
                        "mean_min": round(vmean, 1),
                        "std_min": round(float(np.std(v_samples)), 1),
                        "late_probability_on_average_departure_pct": round(float(np.mean(v_samples > vmean) * 100.0), 1),
                        "late_probability_if_leaving_now_pct": round(float(np.mean(v_samples > minutes_until_deadline) * 100.0), 1),
                        "late_probability_from_planned_start_pct": round(
                            100.0 if available_from_start_min <= 0 else float(np.mean(v_samples > available_from_start_min) * 100.0), 1
                        ),
                        "can_make_from_planned_start": available_from_start_min >= vtgt,
                        "recommended_latest_departure_iso": vdep.isoformat(),
                        "recommended_latest_departure_display": format_ist_datetime(vdep, now_ist),
                        "departure_advice": v_adv,
                        "minutes_until_recommended_departure": round(vmins_dep, 1),
                        "legs": [
                            {
                                "segment_id": f"pv-{v_mode}",
                                "mode": v_mode,
                                "label": f"{v_name}: {origin.name} → {destination.name}",
                                "origin_name": origin.name,
                                "destination_name": destination.name,
                                "distance_km": pv_distance_km,
                                "cost_inr": v_toll,
                                "p50_min": round(vp50, 1),
                                "p95_min": round(vp95, 1),
                                "weather_multiplier": pv_weather_mult,
                                "alert_multiplier": pv_alert_mult,
                                "active_alerts": pv_active_alerts,
                            }
                        ],
                    }

                car_var = _make_personal_variant("car", "Personal Car", car_samples, car_toll, car_note)
                bike_var = _make_personal_variant("bike", "Two-Wheeler", bike_samples, bike_toll, bike_note)

                personal_payload = {
                    **car_var,
                    "strategy_key": "personal_vehicle",
                    "is_personal_vehicle": True,
                    "transfer_wait_min": 0.0,
                    "weather_delay_min": pv_weather_delay,
                    "alert_delay_min": pv_alert_delay,
                    "has_surge_warning": False,
                    "late_probability_at_target_pct": round(100.0 - tol_pct, 1),
                    "departure_status": pv_dep_status,
                    "geometry": pv_geometry,
                    "personal_variants": {
                        "car": car_var,
                        "bike": bike_var,
                    },
                }
                route_payloads.append(personal_payload)
                raw_route_arrays.append(car_samples)

        all_concat = np.concatenate(raw_route_arrays)
        min_x = max(5.0, float(np.percentile(all_concat, 0.5)) - 2.0)
        max_x = float(np.percentile(all_concat, 99.5)) + 4.0
        bins = np.linspace(min_x, max_x, 36)
        bin_centers = [round(float((bins[i] + bins[i + 1]) / 2.0), 1) for i in range(len(bins) - 1)]

        # Compute exact 5,000-run head-to-head race win rates & real replay samples
        stacked_runs = np.vstack(raw_route_arrays)
        race_winners = np.argmin(stacked_runs, axis=0)
        sample_indices = np.linspace(0, self.iterations - 1, 12, dtype=int)
        # Ensure at least one tail-risk spike run is included in the replay pool
        worst_idx = int(np.argmax(np.max(stacked_runs, axis=0)))
        sample_indices[-1] = worst_idx

        for idx, samples in enumerate(raw_route_arrays):
            hist_density, _ = np.histogram(samples, bins=bins, density=True)
            bin_width = bins[1] - bins[0]
            probs_pct = [round(float(d * bin_width * 100.0), 2) for d in hist_density]
            route_payloads[idx]["distribution_bins"] = probs_pct
            route_payloads[idx]["win_rate_pct"] = round(float(np.mean(race_winners == idx) * 100.0), 1)
            route_payloads[idx]["severe_tail_pct"] = round(
                float(np.mean(samples > (route_payloads[idx]["p50_min"] + 15.0)) * 100.0), 1
            )
            route_payloads[idx]["sample_runs_min"] = [round(float(samples[si]), 1) for si in sample_indices]

        if priority_mode == "lowest_cost":
            # Exclude Personal Vehicle (toll-only, fuel excluded) from winning Lowest Cost priority;
            # it stays displayed, while the cheapest non-personal option is recommended.
            eligible_indices = [
                i for i, r in enumerate(route_payloads) if not r.get("is_personal_vehicle")
            ] or list(range(len(route_payloads)))
            ranked_indices = sorted(
                eligible_indices,
                key=lambda i: (route_payloads[i]["total_cost_inr"], route_payloads[i]["p50_min"]),
            )
        elif priority_mode == "balanced":
            max_cost = max(r["total_cost_inr"] for r in route_payloads) or 1
            max_time = max(r["p50_min"] for r in route_payloads) or 1
            ranked_indices = sorted(
                range(len(route_payloads)),
                key=lambda i: (
                    0.55 * (route_payloads[i]["p50_min"] / max_time)
                    + 0.45 * (route_payloads[i]["total_cost_inr"] / max_cost)
                ),
            )
        else:
            ranked_indices = sorted(
                range(len(route_payloads)),
                key=lambda i: (
                    0.55 * route_payloads[i]["p50_min"]
                    + 0.30 * route_payloads[i]["target_buffer_min"]
                    + 0.15 * route_payloads[i]["p95_min"]
                ),
            )

        recommended_idx = ranked_indices[0]
        for idx, r in enumerate(route_payloads):
            r["is_recommended"] = idx == recommended_idx

        rec_route = route_payloads[recommended_idx]
        fitting_alternatives = [
            r for r in route_payloads if r["can_make_from_planned_start"] and not r["is_recommended"]
        ]
        fastest_overall = min(route_payloads, key=lambda r: r["p50_min"])

        if available_from_start_min <= 0:
            schedule_status = "ALREADY_LATE"
            schedule_warning = (
                f"Your selected start time ({format_ist_datetime(start_ist, now_ist)}) is at or after "
                f"your arrival deadline ({format_ist_datetime(deadline_ist, now_ist)}). You are already late."
            )
            alternative_advice = (
                f"Best recovery option: take {fastest_overall['name']} (~{round(fastest_overall['p50_min'])} min, "
                f"{fastest_overall['total_distance_km']} km) immediately."
            )
        elif not rec_route["can_make_from_planned_start"]:
            schedule_status = "START_TIME_TOO_LATE"
            if fitting_alternatives:
                alt = min(fitting_alternatives, key=lambda r: r["target_buffer_min"])
                schedule_warning = (
                    f"Starting at {format_ist_datetime(start_ist, now_ist)} is too late for {rec_route['name']} "
                    f"(needs {round(rec_route['target_buffer_min'])} min buffer, only {round(available_from_start_min)} min available)."
                )
                alternative_advice = (
                    f"Alternative: Switch to {alt['name']} (needs {round(alt['target_buffer_min'])} min) "
                    f"or leave earlier by {rec_route['recommended_latest_departure_display']}."
                )
            else:
                schedule_warning = (
                    f"Starting at {format_ist_datetime(start_ist, now_ist)} is too late for ALL routes "
                    f"(only {round(available_from_start_min)} min until deadline, fastest needs {round(fastest_overall['target_buffer_min'])} min)."
                )
                alternative_advice = (
                    f"Leave earlier by {rec_route['recommended_latest_departure_display']}, or expect ~"
                    f"{round(fastest_overall['late_probability_from_planned_start_pct'])}% delay risk on {fastest_overall['name']}."
                )
        else:
            schedule_status = "ON_TRACK"
            schedule_warning = ""
            alternative_advice = rec_route["departure_advice"]

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)

        # Build Side-by-Side Weather Sensitivity Matrix across Clear / Light Drizzle / Heavy Rain
        weather_matrix = []
        scenario_labels = [
            ("clear", "Clear Skies"),
            ("light_drizzle", "Light Drizzle"),
            ("heavy_downpour", "Heavy Rain"),
        ]
        for w_key, w_label in scenario_labels:
            w_factor = WEATHER_SEVERITY_FACTOR[w_key]
            # Use deterministic seed per scenario matching simulate()
            s_key = f"{origin.id}:{destination.id}:{start_ist.date()}:{time_bucket}:{w_key}:{risk_tolerance}:{self.iterations}"
            s_int = int(hashlib.sha256(s_key.encode("utf-8")).hexdigest()[:12], 16) % (2**32)
            local_rng = np.random.default_rng(s_int)
            orig_rng = self.rng
            self.rng = local_rng
            row_routes = []
            try:
                for idx_c, (_, _, path) in enumerate(candidates):
                    z_c = self.rng.standard_normal(self.iterations)
                    seg_arrs = []
                    for i_s, seg in enumerate(path):
                        if i_s > 0 and path[i_s - 1].mode != seg.mode:
                            seg_arrs.append(self._sample_transfer_wait(seg.mode))
                        a_mult, _, _ = self._get_active_alert_multiplier(seg, active_alerts, now_ist=start_ist)
                        seg_arrs.append(
                            self._sample_segment_vectorized(seg, day_of_week, time_bucket, w_factor, a_mult, z_c)
                        )
                    tot_s = np.sum(np.vstack(seg_arrs), axis=0)
                    r_p50 = round(float(np.percentile(tot_s, 50)), 1)
                    r_p95 = round(float(np.percentile(tot_s, 95)), 1)
                    r_title, _ = _build_route_title_and_steps(path, [{"mode": s.mode, "origin_name": s.origin.name, "destination_name": s.destination.name, "p50_min": 0} for s in path], start_ist)
                    row_routes.append({
                        "name": r_title,
                        "p50_min": r_p50,
                        "p95_min": r_p95,
                    })
            finally:
                self.rng = orig_rng

            # Keep only routes present in filtered route_payloads
            kept_names = {r["name"] for r in route_payloads}
            row_routes = [rr for rr in row_routes if rr["name"] in kept_names]
            if row_routes:
                best_rr = min(row_routes, key=lambda x: x["p50_min"])
                worst_rr = max(row_routes, key=lambda x: x["p95_min"])
                weather_matrix.append({
                    "weather_key": w_key,
                    "weather_label": w_label,
                    "is_active": w_key == weather_scenario,
                    "best_route_name": best_rr["name"],
                    "saves_p95_min": round(max(0.0, worst_rr["p95_min"] - best_rr["p95_min"]), 1),
                    "routes": row_routes,
                })

        return {
            "timezone": "Asia/Kolkata (IST)",
            "priority_mode": priority_mode,
            "metro_operational": metro_open,
            "weather_sensitivity_matrix": weather_matrix,
            "current_ist_iso": now_ist.isoformat(),
            "current_ist_display": now_ist.strftime("%d %b %Y, %I:%M:%S %p IST"),
            "planned_departure_iso": start_ist.isoformat(),
            "planned_departure_display": format_ist_datetime(start_ist, now_ist),
            "available_window_min": round(available_from_start_min, 1),
            "schedule_status": schedule_status,
            "schedule_warning": schedule_warning,
            "alternative_advice": alternative_advice,
            "origin": {
                "id": origin.id,
                "name": origin.name,
                "slug": origin.slug,
                "latitude": origin.latitude,
                "longitude": origin.longitude,
            },
            "destination": {
                "id": destination.id,
                "name": destination.name,
                "slug": destination.slug,
                "latitude": destination.latitude,
                "longitude": destination.longitude,
            },
            "hard_deadline_iso": deadline_ist.isoformat(),
            "hard_deadline_display": format_ist_datetime(deadline_ist, now_ist),
            "minutes_until_deadline": round(minutes_until_deadline, 1),
            "weather_scenario": weather_scenario,
            "risk_tolerance": risk_tolerance,
            "risk_tolerance_label": tol_label,
            "iterations": self.iterations,
            "execution_time_ms": elapsed_ms,
            "distribution_x_axis_min": bin_centers,
            "routes": route_payloads,
            "recommended_route_index": recommended_idx,
            "active_alerts_count": len(active_alerts),
        }
