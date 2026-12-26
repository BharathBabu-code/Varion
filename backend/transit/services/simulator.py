"""
Vectorized NumPy/SciPy Monte Carlo Commute Reliability Engine.
Executes 5,000 stochastic multi-modal iterations per route in <50ms,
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
    "transfer_wait": "Transfer Wait",
}


def _build_route_title_and_steps(path: List[CorridorSegment], legs_summary: List[dict]) -> Tuple[str, str]:
    """Build a clear human-readable route title and step-by-step mode instructions."""
    mode_names = []
    for seg in path:
        if seg.mode == "transfer_wait":
            continue
        m_name = MODE_DISPLAY_NAME.get(seg.mode, seg.mode.title())
        if not mode_names or mode_names[-1] != m_name:
            mode_names.append(m_name)

    if len(mode_names) == 1:
        title = f"Direct {mode_names[0]}"
    else:
        title = " → ".join(mode_names)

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
    """Finds multi-modal candidate routes and runs vectorized 5,000-iteration simulations."""

    def __init__(self, iterations: int = 5000):
        max_iter = getattr(settings, "MAX_MONTE_CARLO_ITERATIONS", 5000)
        self.iterations = max(500, min(int(iterations), max_iter))
        self.rng = np.random.default_rng()

    def _find_candidate_routes(
        self, origin: TransitNode, destination: TransitNode
    ) -> List[Tuple[str, str, List[CorridorSegment]]]:
        """
        Discover diverse candidate routes between origin and destination:
        1. Direct / Road-only route (Cab / Auto / Bus)
        2. Multi-modal Metro-anchored route (Auto/Walk -> Namma Metro -> Walk/Auto)
        3. Express Bus / Alternative multi-modal route (if distinct)
        """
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

        metro_multi = dijkstra({"metro", "auto", "walk", "transfer_wait"}, prefer_metro_bonus=0.45)
        if metro_multi and any(s.mode == "metro" for s in metro_multi):
            add_candidate("metro_multimodal", "Auto + Namma Metro + Walk", metro_multi)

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
            any_path = dijkstra({"cab", "auto", "metro", "bus", "walk", "transfer_wait"})
            add_candidate("optimal_any", "Mixed Multi-Modal", any_path)

        return candidates[:3]

    def _get_active_alert_multiplier(
        self, segment: CorridorSegment, active_alerts: List[DisruptionAlert]
    ) -> Tuple[float, List[dict]]:
        mult = 1.0
        matched = []
        zones = {segment.origin.zone_tag, segment.destination.zone_tag}
        for alert in active_alerts:
            zone_hit = bool(zones.intersection(set(alert.affected_zones or [])))
            mode_hit = segment.mode in (alert.affected_modes or [])
            if zone_hit and mode_hit:
                mult = min(3.0, mult * alert.severity_multiplier)
                matched.append(
                    {
                        "id": alert.id,
                        "title": alert.title,
                        "severity_multiplier": alert.severity_multiplier,
                    }
                )
        return mult, matched

    def _sample_segment_vectorized(
        self,
        segment: CorridorSegment,
        day_of_week: int,
        time_bucket: int,
        weather_factor: float,
        alert_mult: float,
    ) -> np.ndarray:
        obs_stats = TravelObservation.objects.filter(
            segment=segment,
            day_of_week=day_of_week,
            time_bucket__gte=max(0, time_bucket - 2),
            time_bucket__lte=min(95, time_bucket + 2),
        ).aggregate(avg_dur=Avg("observed_duration_min"), std_dur=StdDev("observed_duration_min"))

        base_mean = obs_stats["avg_dur"] or segment.base_duration_min
        base_std = obs_stats["std_dur"] or segment.base_std_min
        base_std = max(0.5, float(base_std))

        weather_mult = 1.0 + (weather_factor * segment.weather_sensitivity)
        total_mult = weather_mult * alert_mult

        mean_eff = float(base_mean) * total_mult
        std_eff = float(base_std) * (total_mult ** 1.35)

        if segment.mode in ("cab", "auto", "bus"):
            variance = std_eff ** 2
            sigma2 = np.log(1.0 + variance / (mean_eff ** 2))
            sigma = np.sqrt(max(1e-4, sigma2))
            mu = np.log(mean_eff) - 0.5 * sigma2
            samples = self.rng.lognormal(mean=mu, sigma=sigma, size=self.iterations)
        elif segment.mode == "metro":
            std_tight = max(0.4, std_eff * 0.75)
            shape = (mean_eff / std_tight) ** 2
            scale = (std_tight ** 2) / mean_eff
            samples = self.rng.gamma(shape=shape, scale=scale, size=self.iterations)
        elif segment.mode == "transfer_wait":
            base_wait = self.rng.uniform(1.0, max(2.0, mean_eff * 1.4), size=self.iterations)
            missed_mask = self.rng.random(self.iterations) < 0.08
            missed_penalty = self.rng.exponential(scale=max(3.0, mean_eff), size=self.iterations)
            samples = base_wait + np.where(missed_mask, missed_penalty, 0.0)
        else:
            shape = (mean_eff / max(0.5, std_eff)) ** 2
            scale = (max(0.5, std_eff) ** 2) / mean_eff
            samples = self.rng.gamma(shape=shape, scale=scale, size=self.iterations)

        return np.clip(samples, 0.5, 360.0)

    def simulate(
        self,
        origin: TransitNode,
        destination: TransitNode,
        hard_deadline: datetime,
        planned_departure: Optional[datetime] = None,
        risk_tolerance: str = "balanced",
        weather_scenario: str = "clear",
        priority_mode: str = "time_reliability",
    ) -> dict:
        """Run 5,000-iteration Monte Carlo simulation anchored strictly to IST."""
        t0 = time.perf_counter()

        now_ist = timezone.now().astimezone(IST_TZ)
        if timezone.is_naive(hard_deadline):
            deadline_ist = hard_deadline.replace(tzinfo=IST_TZ)
        else:
            deadline_ist = hard_deadline.astimezone(IST_TZ)

        if planned_departure is not None:
            if timezone.is_naive(planned_departure):
                start_ist = planned_departure.replace(tzinfo=IST_TZ)
            else:
                start_ist = planned_departure.astimezone(IST_TZ)
        else:
            start_ist = now_ist

        minutes_until_deadline = (deadline_ist - now_ist).total_seconds() / 60.0
        if minutes_until_deadline <= 1.0:
            raise ValueError("Must Arrive By time must be in the future (IST).")
        if minutes_until_deadline > 7 * 24 * 60:
            raise ValueError("Deadline must be within 7 days from current IST time.")

        available_from_start_min = (deadline_ist - start_ist).total_seconds() / 60.0

        tol_label, tol_pct = RISK_TOLERANCE_MAP.get(risk_tolerance, RISK_TOLERANCE_MAP["balanced"])
        weather_factor = WEATHER_SEVERITY_FACTOR.get(weather_scenario, 0.0)

        day_of_week = start_ist.weekday()
        time_bucket = (start_ist.hour * 60 + start_ist.minute) // 15

        active_alerts = list(
            DisruptionAlert.objects.filter(is_active=True, expires_at__gt=now_ist)
        )

        candidates = self._find_candidate_routes(origin, destination)
        if not candidates:
            raise ValueError(
                f"No multi-modal corridor found between {origin.name} and {destination.name}."
            )

        raw_route_arrays = []
        route_payloads = []

        for strategy_key, label, path in candidates:
            segment_samples_list = []
            clear_samples_list = []
            legs_summary = []
            total_cost_inr = 0
            total_distance_km = 0.0
            route_geometry: List[List[float]] = []

            for seg in path:
                alert_mult, matched_alerts = self._get_active_alert_multiplier(seg, active_alerts)
                samples = self._sample_segment_vectorized(
                    seg, day_of_week, time_bucket, weather_factor, alert_mult
                )
                clear_samples = (
                    samples
                    if weather_factor == 0.0
                    else self._sample_segment_vectorized(seg, day_of_week, time_bucket, 0.0, alert_mult)
                )
                segment_samples_list.append(samples)
                clear_samples_list.append(clear_samples)

                seg_p50 = float(np.percentile(samples, 50))
                seg_p95 = float(np.percentile(samples, 95))
                total_cost_inr += seg.base_cost_inr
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

            total_samples = np.sum(np.vstack(segment_samples_list), axis=0)
            clear_total_samples = np.sum(np.vstack(clear_samples_list), axis=0)
            raw_route_arrays.append(total_samples)

            p50 = float(np.percentile(total_samples, 50))
            clear_p50 = float(np.percentile(clear_total_samples, 50))
            weather_delay_min = max(0.0, round(p50 - clear_p50, 1))
            p80 = float(np.percentile(total_samples, 80))
            p95 = float(np.percentile(total_samples, 95))
            target_dur = float(np.percentile(total_samples, tol_pct))

            # Exact optimal departure time = deadline - target_buffer (not an arbitrary 24h early!)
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

            late_on_p50_pct = float(np.mean(total_samples > p50) * 100.0)
            late_if_now_pct = float(np.mean(total_samples > minutes_until_deadline) * 100.0)
            late_from_start_pct = (
                100.0
                if available_from_start_min <= 0
                else float(np.mean(total_samples > available_from_start_min) * 100.0)
            )
            can_make_from_start = available_from_start_min >= target_dur

            route_title, mode_steps_summary = _build_route_title_and_steps(path, legs_summary)

            route_payloads.append(
                {
                    "strategy_key": strategy_key,
                    "name": route_title,
                    "mode_steps_summary": mode_steps_summary,
                    "total_distance_km": round(total_distance_km, 1),
                    "total_cost_inr": total_cost_inr,
                    "p50_min": round(p50, 1),
                    "p80_min": round(p80, 1),
                    "p95_min": round(p95, 1),
                    "weather_delay_min": weather_delay_min,
                    "target_buffer_min": round(target_dur, 1),
                    "mean_min": round(float(np.mean(total_samples)), 1),
                    "std_min": round(float(np.std(total_samples)), 1),
                    "late_probability_at_target_pct": round(100.0 - tol_pct, 1),
                    "late_probability_on_average_departure_pct": round(late_on_p50_pct, 1),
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

        all_concat = np.concatenate(raw_route_arrays)
        min_x = max(5.0, float(np.percentile(all_concat, 0.5)) - 2.0)
        max_x = float(np.percentile(all_concat, 99.5)) + 4.0
        bins = np.linspace(min_x, max_x, 36)
        bin_centers = [round(float((bins[i] + bins[i + 1]) / 2.0), 1) for i in range(len(bins) - 1)]

        for idx, samples in enumerate(raw_route_arrays):
            hist_density, _ = np.histogram(samples, bins=bins, density=True)
            bin_width = bins[1] - bins[0]
            probs_pct = [round(float(d * bin_width * 100.0), 2) for d in hist_density]
            route_payloads[idx]["distribution_bins"] = probs_pct

        if priority_mode == "lowest_cost":
            ranked_indices = sorted(
                range(len(route_payloads)),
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
            # Time & Reliability: prioritize fast typical time + bounded worst-case tail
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

        return {
            "timezone": "Asia/Kolkata (IST)",
            "priority_mode": priority_mode,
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
