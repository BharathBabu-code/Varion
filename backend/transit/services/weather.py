"""
Live & Forecast Weather Service powered by Open-Meteo (free, no API key required).
Uses SSRF-validated HTTPS requests with a strict 5-second timeout.
"""

from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

import requests
from django.utils import timezone

from transit.services.security import SSRFValidationError, validate_external_url

IST_TZ = ZoneInfo("Asia/Kolkata")
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


def _classify_weather(precip_mm: float, weather_code: int) -> tuple[str, str]:
    """Map precipitation (mm) and WMO weather code to TailRisk weather scenario + label."""
    # WMO codes: 51-57 drizzle, 61-67 rain, 80-82 showers, 95-99 thunderstorm
    if precip_mm >= 4.0 or weather_code in (65, 81, 82, 95, 96, 99):
        return "heavy_downpour", "Heavy Rain / Downpour"
    if precip_mm >= 0.3 or weather_code in (51, 53, 55, 56, 57, 61, 63, 80):
        return "light_drizzle", "Light Rain / Drizzle"
    if weather_code in (1, 2, 3, 45, 48):
        return "clear", "Partly Cloudy / Clear"
    return "clear", "Clear Skies"


def fetch_region_weather(
    latitude: float,
    longitude: float,
    target_time: Optional[datetime] = None,
) -> dict:
    """
    Fetch current weather (if target_time is near now) or hourly forecast (if future)
    for the given Bengaluru coordinates via Open-Meteo.
    Falls back gracefully if offline.
    """
    now_ist = timezone.now().astimezone(IST_TZ)
    if target_time is None:
        target_ist = now_ist
    elif timezone.is_naive(target_time):
        target_ist = target_time.replace(tzinfo=IST_TZ)
    else:
        target_ist = target_time.astimezone(IST_TZ)

    is_future = (target_ist - now_ist).total_seconds() > 15 * 60

    try:
        validated_url, _ = validate_external_url(OPEN_METEO_URL)
        resp = requests.get(
            validated_url,
            params={
                "latitude": round(latitude, 4),
                "longitude": round(longitude, 4),
                "current": "temperature_2m,precipitation,weather_code",
                "hourly": "temperature_2m,precipitation,weather_code",
                "timezone": "Asia/Kolkata",
                "forecast_days": 7,
            },
            timeout=5,
            allow_redirects=False,
        )
        resp.raise_for_status()
        data = resp.json()

        current = data.get("current", {})
        cur_temp_c = float(current.get("temperature_2m", 26.0))
        cur_precip_mm = float(current.get("precipitation", 0.0))
        cur_wcode = int(current.get("weather_code", 0))
        cur_scenario, cur_label = _classify_weather(cur_precip_mm, cur_wcode)

        if is_future and "hourly" in data:
            hourly = data["hourly"]
            times = hourly.get("time", [])
            target_hour_str = target_ist.strftime("%Y-%m-%dT%H:00")
            idx = times.index(target_hour_str) if target_hour_str in times else 0
            temp_c = float(hourly["temperature_2m"][idx])
            precip_mm = float(hourly["precipitation"][idx])
            wcode = int(hourly["weather_code"][idx])
            scenario, label = _classify_weather(precip_mm, wcode)
            return {
                "source": "open-meteo-forecast",
                "is_forecast": True,
                "forecast_time_ist": target_ist.strftime("%d %b, %I:%M %p IST"),
                "weather_scenario": scenario,
                "condition_label": label,
                "temperature_c": round(temp_c, 1),
                "precipitation_mm": round(precip_mm, 1),
                "live_time_ist": now_ist.strftime("%d %b, %I:%M %p IST"),
                "live_weather_scenario": cur_scenario,
                "live_condition_label": cur_label,
                "live_temperature_c": round(cur_temp_c, 1),
                "live_precipitation_mm": round(cur_precip_mm, 1),
            }

        return {
            "source": "open-meteo-live",
            "is_forecast": False,
            "forecast_time_ist": now_ist.strftime("%d %b, %I:%M %p IST"),
            "weather_scenario": cur_scenario,
            "condition_label": cur_label,
            "temperature_c": round(cur_temp_c, 1),
            "precipitation_mm": round(cur_precip_mm, 1),
            "live_time_ist": now_ist.strftime("%d %b, %I:%M %p IST"),
            "live_weather_scenario": cur_scenario,
            "live_condition_label": cur_label,
            "live_temperature_c": round(cur_temp_c, 1),
            "live_precipitation_mm": round(cur_precip_mm, 1),
        }
    except (SSRFValidationError, Exception):
        return {
            "source": "offline-fallback",
            "is_forecast": is_future,
            "forecast_time_ist": target_ist.strftime("%d %b, %I:%M %p IST"),
            "weather_scenario": "clear",
            "condition_label": "Clear Skies (Offline Default)",
            "temperature_c": 25.0,
            "precipitation_mm": 0.0,
            "live_time_ist": now_ist.strftime("%d %b, %I:%M %p IST"),
            "live_weather_scenario": "clear",
            "live_condition_label": "Clear Skies (Offline Default)",
            "live_temperature_c": 25.0,
            "live_precipitation_mm": 0.0,
        }
