"""Full-graph reproducible performance, coverage, and integrity benchmark for Varion."""

import statistics
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
from django.core.management.base import BaseCommand
from django.db import connection
from django.utils import timezone

from transit.models import CorridorSegment, DisruptionAlert, TransitNode, TravelObservation
from transit.services.simulator import MonteCarloEngine

IST_TZ = ZoneInfo("Asia/Kolkata")


class Command(BaseCommand):
    help = "Run full-graph (all 182 O-D pairs x 5,000 iterations) latency, coverage, and routing integrity benchmarks."

    def handle(self, *args, **options):
        nodes = list(TransitNode.objects.all().order_by("slug"))
        total_pairs = len(nodes) * (len(nodes) - 1)

        d_tom = timezone.now().astimezone(IST_TZ).date() + timedelta(days=1)
        day_start = datetime(d_tom.year, d_tom.month, d_tom.day, 9, 30, tzinfo=IST_TZ)
        day_deadline = day_start + timedelta(hours=3)

        self.stdout.write("=== VARION FULL-GRAPH BENCHMARK (ALL 182 PAIRS x 5,000 ITERATIONS) ===")
        self.stdout.write(
            f"Dataset: {len(nodes)} nodes | {CorridorSegment.objects.count()} segments | "
            f"{TravelObservation.objects.count():,} observations | "
            f"{DisruptionAlert.objects.filter(is_active=True).count()} active alerts"
        )
        if connection.vendor == "sqlite":
            with connection.cursor() as cur:
                cur.execute("PRAGMA journal_mode;")
                self.stdout.write(f"SQLite journal_mode: {cur.fetchone()[0].upper()}")

        engine = MonteCarloEngine(iterations=5000)
        latencies_ms = []
        total_route_iters = 0
        total_routes_evaluated = 0
        covered = 0
        pv_present = 0
        non_walk_pairs = 0
        bad_road_chains = 0
        bad_walk_chains = 0

        t_wall_start = time.perf_counter()
        for o in nodes:
            for d in nodes:
                if o.id == d.id:
                    continue
                res = engine.simulate(
                    o,
                    d,
                    day_deadline,
                    planned_departure=day_start,
                    weather_scenario="clear",
                    risk_tolerance="balanced",
                )
                routes = res["routes"]
                latencies_ms.append(res["execution_time_ms"])
                total_routes_evaluated += len(routes)
                total_route_iters += res["iterations"] * len(routes)

                if routes:
                    covered += 1
                is_walk_only = {o.slug, d.slug} == {"airport-t1", "airport-t2"}
                if not is_walk_only:
                    non_walk_pairs += 1
                    if any(r.get("is_personal_vehicle") for r in routes):
                        pv_present += 1

                for r in routes:
                    modes = [l["mode"] for l in r["legs"]]
                    for i in range(len(modes) - 1):
                        if modes[i] in ("cab", "auto") and modes[i + 1] in ("cab", "auto"):
                            bad_road_chains += 1
                        if modes[i] in ("cab", "auto") and modes[i + 1] == "walk":
                            bad_walk_chains += 1

        wall_sec = time.perf_counter() - t_wall_start
        p95_ms = float(np.percentile(latencies_ms, 95))

        self.stdout.write("\n--- Performance (All 182 Pairs x 5,000 iterations/route) ---")
        self.stdout.write(f"  Total simulations run: {len(latencies_ms)}")
        self.stdout.write(f"  Total routes evaluated: {total_routes_evaluated}")
        self.stdout.write(f"  Total route-iterations: {total_route_iters:,}")
        self.stdout.write(f"  Wall time: {wall_sec:.2f} s")
        self.stdout.write(f"  Avg latency: {statistics.mean(latencies_ms):.2f} ms")
        self.stdout.write(f"  Median (p50) latency: {statistics.median(latencies_ms):.2f} ms")
        self.stdout.write(f"  p95 latency: {p95_ms:.2f} ms")
        self.stdout.write(f"  Min / Max latency: {min(latencies_ms):.2f} ms / {max(latencies_ms):.2f} ms")
        self.stdout.write(f"  Throughput: {total_route_iters / max(wall_sec, 1e-6):,.0f} route-iterations/sec")

        self.stdout.write("\n--- Coverage & Routing Integrity ---")
        self.stdout.write(f"  Connected O-D pairs: {covered}/{total_pairs} ({covered / total_pairs * 100:.1f}%)")
        self.stdout.write(f"  Personal Vehicle coverage (non-walk): {pv_present}/{non_walk_pairs} ({pv_present / max(1, non_walk_pairs) * 100:.1f}%)")
        self.stdout.write(f"  Consecutive cab/auto violations: {bad_road_chains}")
        self.stdout.write(f"  Auto/Cab -> Walk backtrack violations: {bad_walk_chains}")
