import os
from typing import Any, Dict, List, Optional
import requests
from dotenv import load_dotenv

load_dotenv(override=True)

DEFAULT_TIMEOUT = 10


def _get_env(name: str) -> str:
    return (os.getenv(name) or "").strip()


# ---------------------------------------------------------------------------
# 1. Weather: OpenWeatherMap (key) -> Open-Meteo (free live, no key)
# ---------------------------------------------------------------------------
def fetch_live_weather(destination: str) -> Optional[Dict[str, Any]]:
    owm_key = _get_env("OPENWEATHER_API_KEY")
    if owm_key:
        try:
            resp = requests.get(
                "https://api.openweathermap.org/data/2.5/weather",
                params={"q": destination, "appid": owm_key, "units": "metric"},
                timeout=DEFAULT_TIMEOUT,
            )
            resp.raise_for_status()
            data = resp.json()
            temp = data["main"]["temp"]
            temp_min = data["main"]["temp_min"]
            temp_max = data["main"]["temp_max"]
            desc = data["weather"][0]["description"].capitalize()
            return {
                "expected_condition": desc,
                "temperature_range_c": f"{round(temp_min)}°C – {round(temp_max)}°C (now {round(temp)}°C)",
                "travel_advisory": f"Live reading via OpenWeatherMap: {desc}, humidity {data['main'].get('humidity', '?')}%.",
                "data_source": "live_api",
            }
        except Exception:
            pass

    # Free zero-key fallback: geocode via Open-Meteo then fetch forecast
    try:
        geo = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": destination, "count": 1, "language": "en", "format": "json"},
            timeout=DEFAULT_TIMEOUT,
        )
        geo.raise_for_status()
        results = geo.json().get("results") or []
        if not results:
            return None
        lat, lon = results[0]["latitude"], results[0]["longitude"]
        fc = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "daily": "temperature_2m_max,temperature_2m_min,precipitation_probability_max",
                "timezone": "auto",
                "forecast_days": 1,
            },
            timeout=DEFAULT_TIMEOUT,
        )
        fc.raise_for_status()
        daily = fc.json().get("daily") or {}
        t_min = round(daily["temperature_2m_min"][0])
        t_max = round(daily["temperature_2m_max"][0])
        rain_prob = daily.get("precipitation_probability_max", [0])[0]
        condition = "Chance of Rain" if rain_prob >= 50 else "Mostly Clear / Partly Cloudy"
        advisory = (
            f"Live forecast via Open-Meteo: {rain_prob}% max rain probability. "
            + ("Keep indoor backup stops ready." if rain_prob >= 50 else "Good conditions for outdoor sightseeing.")
        )
        return {
            "expected_condition": condition,
            "temperature_range_c": f"{t_min}°C – {t_max}°C",
            "travel_advisory": advisory,
            "data_source": "live_api",
        }
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 2. Geocoding: Google Maps (key) -> OpenStreetMap Nominatim (free, no key)
# ---------------------------------------------------------------------------
def geocode_place(place_name: str, destination: str = "") -> Optional[Dict[str, Any]]:
    query = f"{place_name}, {destination}".strip(", ")
    gmaps_key = _get_env("GOOGLE_MAPS_API_KEY")
    if gmaps_key:
        try:
            resp = requests.get(
                "https://maps.googleapis.com/maps/api/geocode/json",
                params={"address": query, "key": gmaps_key},
                timeout=DEFAULT_TIMEOUT,
            )
            resp.raise_for_status()
            results = resp.json().get("results") or []
            if results:
                loc = results[0]["geometry"]["location"]
                return {"lat": loc["lat"], "lng": loc["lng"], "data_source": "live_api"}
        except Exception:
            pass

    try:
        resp = requests.get(
            "https://nominatim.openstreetmap.org/search",
            params={"q": query, "format": "json", "limit": 1},
            headers={"User-Agent": "TRIPWISE-MultiAgent-Planner/2.0"},
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        results = resp.json() or []
        if results:
            return {
                "lat": float(results[0]["lat"]),
                "lng": float(results[0]["lon"]),
                "data_source": "live_api",
            }
    except Exception:
        return None
    return None


# ---------------------------------------------------------------------------
# 3. Amadeus OAuth2 + Flight Offer Check (requires AMADEUS_CLIENT_ID/SECRET)
# ---------------------------------------------------------------------------
def _amadeus_base_url() -> str:
    env = _get_env("AMADEUS_ENV").lower()
    return "https://api.amadeus.com" if env == "production" else "https://test.api.amadeus.com"


def get_amadeus_token() -> Optional[str]:
    client_id = _get_env("AMADEUS_CLIENT_ID")
    client_secret = _get_env("AMADEUS_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None
    try:
        resp = requests.post(
            f"{_amadeus_base_url()}/v1/security/oauth2/token",
            data={
                "grant_type": "client_credentials",
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        return resp.json().get("access_token")
    except Exception:
        return None


def search_amadeus_flights(
    origin_iata: str,
    destination_iata: str,
    departure_date: str,
    adults: int = 1,
    max_results: int = 3,
) -> Optional[List[Dict[str, Any]]]:
    token = get_amadeus_token()
    if not token:
        return None
    try:
        resp = requests.get(
            f"{_amadeus_base_url()}/v2/shopping/flight-offers",
            headers={"Authorization": f"Bearer {token}"},
            params={
                "originLocationCode": origin_iata.upper(),
                "destinationLocationCode": destination_iata.upper(),
                "departureDate": departure_date,
                "adults": adults,
                "currencyCode": "INR",
                "max": max_results,
            },
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        offers = resp.json().get("data") or []
        return [
            {
                "price_inr": float(o["price"]["total"]),
                "airline": (o.get("validatingAirlineCodes") or ["N/A"])[0],
                "duration": o["itineraries"][0]["duration"],
                "data_source": "live_api",
            }
            for o in offers
        ]
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 4. Currency Exchange (optional; requires EXCHANGERATE_API_KEY)
# ---------------------------------------------------------------------------
def convert_currency(amount: float, from_curr: str = "INR", to_curr: str = "USD") -> Optional[Dict[str, Any]]:
    fx_key = _get_env("EXCHANGERATE_API_KEY")
    if not fx_key:
        return None
    try:
        resp = requests.get(
            f"https://v6.exchangerate-api.com/v6/{fx_key}/pair/{from_curr.upper()}/{to_curr.upper()}/{amount}",
            timeout=DEFAULT_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        return {
            "converted_amount": round(float(data["conversion_result"]), 2),
            "rate": float(data["conversion_rate"]),
            "data_source": "live_api",
        }
    except Exception:
        return None