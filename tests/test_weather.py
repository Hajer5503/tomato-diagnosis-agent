"""Tests for the weather layer. No network needed: the live API is replaced by fake responses."""

from datetime import UTC, datetime, timedelta

import pytest
import requests

from tomato_agent.server import weather
from tomato_agent.server.weather import WeatherError, disease_pressure, get_weather, summarize_hourly


def fake_hourly(start: datetime, hours: int = 96, rain_at: int | None = None) -> dict:
    """Hourly series like Open-Meteo's: 15 °C, 95 % humidity, dry except one rainy hour."""
    return {
        "time": [(start + timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M") for h in range(hours)],
        "temperature_2m": [15.0] * hours,
        "relative_humidity_2m": [95] * hours,
        "precipitation": [2.0 if h == rain_at else 0.0 for h in range(hours)],
        "precipitation_probability": [80 if h == rain_at else 5 for h in range(hours)],
    }


# ---------- summarize_hourly ----------

def test_summary_of_a_cool_humid_period():
    start = datetime(2026, 12, 11, 0, 0)
    now = start + timedelta(hours=60)  # "now" is hour 60 of the 96-hour series
    s = summarize_hourly(fake_hourly(start, rain_at=66), now)
    assert s["temperature_mean_48h_c"] == 15.0
    assert s["humidity_mean_48h_pct"] == 95.0
    assert s["hours_humidity_above_90_48h"] == 48
    assert s["hours_until_next_rain"] == 6        # rain at hour 66, now is hour 60
    assert s["rain_next_24h_mm"] == 2.0
    assert s["max_rain_probability_next_24h_pct"] == 80


def test_no_rain_forecast_gives_none():
    start = datetime(2026, 12, 11, 0, 0)
    s = summarize_hourly(fake_hourly(start, rain_at=None), start + timedelta(hours=60))
    assert s["hours_until_next_rain"] is None


# ---------- disease_pressure (levels are in French: faible / moyen / élevé) ----------

def test_pressure_pontoise_scenario():
    p = disease_pressure(get_weather("Pontoise", mode="simulated"))
    assert p == {"late_blight_pressure": "élevé", "early_blight_pressure": "faible",
                 "treatment_washoff_risk": "élevé"}


def test_pressure_warm_dry_weather():
    p = disease_pressure(get_weather("Avignon", mode="simulated"))
    assert p["late_blight_pressure"] == "faible"
    assert p["early_blight_pressure"] == "élevé"
    assert p["treatment_washoff_risk"] == "faible"


# ---------- modes and errors ----------

def test_simulated_mode_is_labelled():
    w = get_weather("pontoise", mode="simulated")  # case does not matter
    assert w["status"] == "ok"
    assert w["source"] == "simulated"


@pytest.mark.parametrize(
    "location, mode, error_type",
    [
        ("Pontoise", "down", "weather_unavailable"),
        ("Atlantis", "simulated", "unknown_location"),
        ("   ", "simulated", "invalid_location"),
        ("Pontoise", "sunny", "invalid_mode"),
    ],
)
def test_errors(location, mode, error_type):
    with pytest.raises(WeatherError) as e:
        get_weather(location, mode=mode)
    assert e.value.error_type == error_type


def test_mode_comes_from_environment(monkeypatch):
    monkeypatch.setenv("WEATHER_MODE", "down")
    with pytest.raises(WeatherError):
        get_weather("Pontoise")


# ---------- live mode, with the API replaced by fake responses ----------

class FakeResponse:
    def __init__(self, payload):
        self.payload = payload

    def json(self):
        return self.payload

    def raise_for_status(self):
        pass


def test_live_mode_with_fake_api(monkeypatch):
    start = datetime.now(UTC).replace(tzinfo=None, minute=0, second=0, microsecond=0) - timedelta(hours=48)

    def fake_get(url, params, timeout):
        if url == weather.GEOCODING_URL:
            return FakeResponse({"results": [{"name": "Pontoise", "admin1": "Île-de-France",
                                              "country_code": "FR", "latitude": 49.05, "longitude": 2.1}]})
        return FakeResponse({"utc_offset_seconds": 0, "hourly": fake_hourly(start, rain_at=50)})

    monkeypatch.setattr(weather.requests, "get", fake_get)
    w = get_weather("Pontoise", mode="live")
    assert w["source"] == "open-meteo"
    assert w["location"] == "Pontoise (Île-de-France, FR)"
    assert w["hours_until_next_rain"] in (1, 2)  # rain 2 h after the 48-h mark
    assert w["disease_pressure"]["late_blight_pressure"] == "élevé"


def test_live_unknown_place(monkeypatch):
    monkeypatch.setattr(weather.requests, "get", lambda url, params, timeout: FakeResponse({}))
    with pytest.raises(WeatherError) as e:
        get_weather("Xyzzy", mode="live")
    assert e.value.error_type == "unknown_location"


def test_live_network_failure(monkeypatch):
    def broken(url, params, timeout):
        raise requests.ConnectionError("no network")

    monkeypatch.setattr(weather.requests, "get", broken)
    with pytest.raises(WeatherError) as e:
        get_weather("Pontoise", mode="live")
    assert e.value.error_type == "weather_unavailable"
