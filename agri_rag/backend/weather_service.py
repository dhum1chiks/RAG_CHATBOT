"""
Open-Meteo weather service — no API key required.
Provides current conditions and 7-day forecast for any location.
"""
import json
import urllib.request
import urllib.parse
from typing import Any, Dict, List, Tuple

WMO_DESCRIPTIONS: Dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Foggy", 48: "Depositing rime fog",
    51: "Light drizzle", 53: "Moderate drizzle", 55: "Dense drizzle",
    61: "Slight rain", 63: "Moderate rain", 65: "Heavy rain",
    71: "Slight snow", 73: "Moderate snow", 75: "Heavy snow",
    77: "Snow grains",
    80: "Slight showers", 81: "Moderate showers", 82: "Violent showers",
    85: "Slight snow showers", 86: "Heavy snow showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Heavy thunderstorm with hail",
}


def _http_get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "AgriRAG/2.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.loads(resp.read().decode())


def geocode(location: str) -> Tuple[float, float, str]:
    """Return (lat, lon, display_name). Raises ValueError if the location is not found."""
    encoded = urllib.parse.quote(location.strip())
    url = (
        "https://geocoding-api.open-meteo.com/v1/search"
        f"?name={encoded}&count=1&language=en&format=json"
    )
    data = _http_get(url)
    results: List[dict] = data.get("results") or []
    if not results:
        raise ValueError(f"Location not found: {location!r}")
    r = results[0]
    display = r.get("name", location)
    country = r.get("country_code", "")
    if country:
        display = f"{display}, {country}"
    return float(r["latitude"]), float(r["longitude"]), display


def _safe_idx(lst: list, i: int, default=None):
    return lst[i] if i < len(lst) else default


def fetch_weather(lat: float, lon: float) -> Dict[str, Any]:
    """Fetch current conditions + 7-day forecast from Open-Meteo."""
    params = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "current": ",".join([
            "temperature_2m", "apparent_temperature",
            "relative_humidity_2m", "precipitation",
            "wind_speed_10m", "weather_code",
        ]),
        "daily": ",".join([
            "temperature_2m_max", "temperature_2m_min",
            "precipitation_sum", "wind_speed_10m_max",
            "weather_code",
        ]),
        "forecast_days": 7,
        "timezone": "auto",
    })
    raw = _http_get(f"https://api.open-meteo.com/v1/forecast?{params}")

    cur   = raw.get("current", {})
    daily = raw.get("daily", {})
    code  = int(cur.get("weather_code", 0))

    dates     = daily.get("time", [])
    max_t     = daily.get("temperature_2m_max", [])
    min_t     = daily.get("temperature_2m_min", [])
    rain      = daily.get("precipitation_sum", [])
    wind_max  = daily.get("wind_speed_10m_max", [])
    d_codes   = daily.get("weather_code", [])

    forecast = []
    for i, date in enumerate(dates):
        dc = int(_safe_idx(d_codes, i, 0))
        forecast.append({
            "date":      date,
            "min":       _safe_idx(min_t,    i),
            "max":       _safe_idx(max_t,    i),
            "rain":      _safe_idx(rain,     i, 0.0),
            "wind_max":  _safe_idx(wind_max, i),
            "code":      dc,
            "condition": WMO_DESCRIPTIONS.get(dc, "Unknown"),
        })

    return {
        "current": {
            "temperature": cur.get("temperature_2m"),
            "feels_like":  cur.get("apparent_temperature"),
            "humidity":    cur.get("relative_humidity_2m"),
            "wind_speed":  cur.get("wind_speed_10m"),
            "precipitation": cur.get("precipitation", 0.0),
            "code":        code,
            "condition":   WMO_DESCRIPTIONS.get(code, "Unknown"),
        },
        "forecast": forecast,
    }


def format_weather_context(weather: Dict[str, Any], location_name: str) -> str:
    """Compact weather string for injection into the LLM agricultural prompt."""
    cur = weather["current"]
    lines = [
        f"[Current weather — {location_name}]: "
        f"{cur['condition']}, {cur['temperature']}°C "
        f"(feels like {cur['feels_like']}°C), "
        f"humidity {cur['humidity']}%, "
        f"wind {cur['wind_speed']} km/h, "
        f"precipitation {cur['precipitation']} mm",
        "[7-day forecast]:",
    ]
    for day in weather["forecast"]:
        lines.append(
            f"  {day['date']}: {day['min']}°C–{day['max']}°C, "
            f"{day['condition']}, rain {day['rain']} mm, wind {day['wind_max']} km/h"
        )
    return "\n".join(lines)
