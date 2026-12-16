"""Weather layer: what the last 48 hours and the next 24 hours look like at the field.

Three modes, chosen with the WEATHER_MODE environment variable:
    live      (default) Open-Meteo API, free and keyless
    simulated scenarios from configs/weather_scenarios.yaml (reproducible tests and demos)
    down      always fails, to test how the agent copes without weather

There is deliberately NO silent fallback from live to simulated: invented weather must
never be presented to a farmer as real. If the API fails, the tool returns an error and
the agent continues without weather.
"""

import os
from datetime import UTC, datetime, timedelta
from pathlib import Path

import requests
import yaml

SCENARIOS_FILE = Path("configs/weather_scenarios.yaml")
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HTTP_TIMEOUT_S = 8
RAIN_THRESHOLD_MM = 0.2  # below this, an hour counts as dry
# Levels are in French: they are shown to a French-speaking farmer, and English words
# ("low", "high") used to leak into the agent's answers.
LOW, MEDIUM, HIGH = "faible", "moyen", "élevé"


class WeatherError(Exception):
    """A weather problem the agent can reason about."""

    def __init__(self, error_type: str, message: str):
        super().__init__(message)
        self.error_type = error_type
        self.message = message


def summarize_hourly(hourly: dict, now: datetime) -> dict:
    """Turn Open-Meteo hourly series into the numbers the agent needs.

    `hourly` has lists 'time', 'temperature_2m', 'relative_humidity_2m', 'precipitation',
    'precipitation_probability'; `now` is in the field's local time (same as hourly['time']).
    """
    times = [datetime.fromisoformat(t) for t in hourly["time"]]
    now_idx = max(i for i, t in enumerate(times) if t <= now)
    past = slice(max(0, now_idx - 47), now_idx + 1)  # last 48 hours, including the current one
    future = slice(now_idx + 1, now_idx + 25)         # next 24 hours

    def values(key: str, part: slice) -> list[float]:
        return [v for v in hourly[key][part] if v is not None]

    temps = values("temperature_2m", past)
    humidity = values("relative_humidity_2m", past)
    rain_next = hourly["precipitation"][future]
    first_rain = next((h for h, mm in enumerate(rain_next, start=1)
                       if mm is not None and mm >= RAIN_THRESHOLD_MM), None)
    return {
        "temperature_now_c": temps[-1],
        "temperature_mean_48h_c": round(sum(temps) / len(temps), 1),
        "humidity_mean_48h_pct": round(sum(humidity) / len(humidity), 1),
        "hours_humidity_above_90_48h": sum(1 for v in humidity if v > 90),
        "rain_last_48h_mm": round(sum(values("precipitation", past)), 1),
        "rain_next_24h_mm": round(sum(v for v in rain_next if v is not None), 1),
        "max_rain_probability_next_24h_pct": max(values("precipitation_probability", future), default=0),
        "hours_until_next_rain": first_rain,
    }


def disease_pressure(w: dict) -> dict:
    """Simple epidemiological reading of the weather (rules of thumb, not a forecast model).

    - mildiou (late blight): cool and saturated air, 10-25 °C with long humid periods
    - alternariose (early blight): warmer weather, about 24-30 °C
    - washoff: rain within 12 h would wash a contact product (e.g. copper) off the leaves
    """
    t = w["temperature_mean_48h_c"]
    humid = w["humidity_mean_48h_pct"] >= 90 or w["hours_humidity_above_90_48h"] >= 10
    if 10 <= t <= 25 and humid:
        late_blight = HIGH
    elif 8 <= t <= 27 and w["humidity_mean_48h_pct"] >= 80:
        late_blight = MEDIUM
    else:
        late_blight = LOW

    if 24 <= t <= 30 and w["humidity_mean_48h_pct"] >= 70:
        early_blight = HIGH
    elif 18 <= t <= 32:
        early_blight = MEDIUM
    else:
        early_blight = LOW

    rain_in = w["hours_until_next_rain"]
    return {
        "late_blight_pressure": late_blight,
        "early_blight_pressure": early_blight,
        "treatment_washoff_risk": HIGH if rain_in is not None and rain_in <= 12 else LOW,
    }


def fetch_live(location: str) -> dict:
    """Geocode the place name, then download 48 h of history + 24 h of forecast from Open-Meteo."""
    try:
        geo = requests.get(GEOCODING_URL, params={"name": location, "count": 1, "language": "fr"},
                           timeout=HTTP_TIMEOUT_S)
        geo.raise_for_status()
        places = geo.json().get("results")
        if not places:
            raise WeatherError("unknown_location", f"No place called '{location}' was found.")
        place = places[0]
        forecast = requests.get(FORECAST_URL, params={
            "latitude": place["latitude"], "longitude": place["longitude"],
            "hourly": "temperature_2m,relative_humidity_2m,precipitation,precipitation_probability",
            "past_days": 2, "forecast_days": 2, "timezone": "auto",
        }, timeout=HTTP_TIMEOUT_S)
        forecast.raise_for_status()
        data = forecast.json()
    except requests.RequestException as e:
        raise WeatherError("weather_unavailable", f"Weather API unreachable ({type(e).__name__}).") from e

    now_local = datetime.now(UTC).replace(tzinfo=None) + timedelta(seconds=data.get("utc_offset_seconds", 0))
    summary = summarize_hourly(data["hourly"], now_local)
    name = f"{place['name']} ({place.get('admin1', '')}, {place.get('country_code', '')})"
    return {"location": name, **summary}


def load_scenario(location: str, scenarios_file: Path = SCENARIOS_FILE) -> dict:
    scenarios = yaml.safe_load(scenarios_file.read_text(encoding="utf-8"))
    key = location.strip().lower()
    if key not in scenarios:
        raise WeatherError("unknown_location",
                           f"No simulated scenario for '{location}'. Available: {', '.join(scenarios)}.")
    scenario = dict(scenarios[key])
    return {"location": scenario.pop("description"), **scenario}


def get_weather(location: str, mode: str | None = None) -> dict:
    """Weather context for a field. Raises WeatherError (see error_type) on any problem."""
    if not location or not location.strip():
        raise WeatherError("invalid_location", "The location is empty.")
    mode = (mode or os.getenv("WEATHER_MODE", "live")).lower()
    if mode == "down":
        raise WeatherError("weather_unavailable", "Weather service unavailable (simulated outage).")
    if mode == "simulated":
        weather, source = load_scenario(location), "simulated"
    elif mode == "live":
        weather, source = fetch_live(location), "open-meteo"
    else:
        raise WeatherError("invalid_mode", f"WEATHER_MODE must be live, simulated or down, not '{mode}'.")
    return {"status": "ok", "source": source, **weather, "disease_pressure": disease_pressure(weather)}
