"""
NEXUS — Azure Maps Service
Supports subscription-key auth and DefaultAzureCredential.
Provides routing, geocoding, and real-time weather via Azure Maps Weather API.
"""

import math
import requests as http_requests
from config import config, get_azure_credential

_BASE = "https://atlas.microsoft.com"


def _auth_headers() -> dict | None:
    """Return auth headers using subscription key or DefaultAzureCredential."""
    if not config.ENABLE_AZURE_MAPS:
        return None

    # Prefer subscription key (simpler, no token refresh)
    if config.AZURE_MAPS_SUBSCRIPTION_KEY:
        return {"subscription-key": config.AZURE_MAPS_SUBSCRIPTION_KEY}

    # Fall back to centralized credential + client-id
    try:
        credential = get_azure_credential()
        token = credential.get_token("https://atlas.microsoft.com/.default")
        return {
            "Authorization": f"Bearer {token.token}",
            "x-ms-client-id": config.AZURE_MAPS_CLIENT_ID,
        }
    except Exception as e:
        print(f"[AzureMaps] Token acquisition failed: {e}")
        return None


# ═══════════════════════════════════════════════════════════════
#  ROUTING
# ═══════════════════════════════════════════════════════════════

def get_route(origin: tuple, destination: tuple, waypoints: list = None) -> dict:
    """Get route between two coordinates. Falls back to straight-line estimate."""
    headers = _auth_headers()
    if headers:
        try:
            coords = f"{origin[0]},{origin[1]}:{destination[0]},{destination[1]}"
            params = {"api-version": "1.0", "query": coords, "travelMode": "truck"}
            if "subscription-key" in headers:
                params["subscription-key"] = headers.pop("subscription-key")
            resp = http_requests.get(f"{_BASE}/route/directions/json", params=params, headers=headers, timeout=10)
            if resp.ok:
                data = resp.json()
                route = data["routes"][0]
                return {
                    "distance_km": route["summary"]["lengthInMeters"] / 1000,
                    "distance_miles": route["summary"]["lengthInMeters"] / 1609.34,
                    "duration_min": route["summary"]["travelTimeInSeconds"] / 60,
                    "traffic_delay_min": route["summary"].get("trafficDelayInSeconds", 0) / 60,
                    "points": [
                        {"lat": p["latitude"], "lng": p["longitude"]}
                        for leg in route["legs"]
                        for p in leg["points"]
                    ],
                    "source": "azure_maps",
                }
            else:
                print(f"[AzureMaps] Route API {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"[AzureMaps] Route API failed: {e}")

    return _estimate_route(origin, destination, waypoints)


def get_alternative_routes(origin: tuple, destination: tuple, max_alternatives: int = 2) -> list[dict]:
    """Get real alternative routes from Azure Maps. Falls back to synthetic variations."""
    headers = _auth_headers()
    if headers:
        try:
            coords = f"{origin[0]},{origin[1]}:{destination[0]},{destination[1]}"
            params = {
                "api-version": "1.0",
                "query": coords,
                "travelMode": "truck",
                "maxAlternatives": max_alternatives,
                "routeType": "fastest",
            }
            if "subscription-key" in headers:
                params["subscription-key"] = headers.pop("subscription-key")
            resp = http_requests.get(
                f"{_BASE}/route/directions/json",
                params=params, headers=headers, timeout=15,
            )
            if resp.ok:
                data = resp.json()
                routes = data.get("routes", [])
                if len(routes) > 1:
                    alternatives = []
                    for idx, route in enumerate(routes[1:], start=1):
                        summary = route["summary"]
                        distance_miles = summary["lengthInMeters"] / 1609.34
                        duration_min = summary["travelTimeInSeconds"] / 60
                        traffic_delay_min = summary.get("trafficDelayInSeconds", 0) / 60
                        alternatives.append({
                            "name": f"Alternative {idx}",
                            "distance_miles": round(distance_miles, 1),
                            "distance_km": round(summary["lengthInMeters"] / 1000, 1),
                            "duration_min": round(duration_min),
                            "traffic_delay_min": round(traffic_delay_min, 1),
                            "points": [
                                {"lat": p["latitude"], "lng": p["longitude"]}
                                for leg in route["legs"]
                                for p in leg["points"]
                            ],
                            "source": "azure_maps",
                        })
                    print(f"[AzureMaps] Returned {len(alternatives)} real alternative route(s)")
                    return alternatives
                else:
                    print("[AzureMaps] No alternative routes returned by API")
            else:
                print(f"[AzureMaps] Alternatives API {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"[AzureMaps] Alternatives API failed: {e}")

    # Fallback: synthetic variations based on estimated base route
    return _mock_alternatives(origin, destination)


# ═══════════════════════════════════════════════════════════════
#  WEATHER — Azure Maps Weather Service
# ═══════════════════════════════════════════════════════════════

def get_current_weather(lat: float, lng: float) -> dict:
    """Get real-time current weather conditions at a coordinate using Azure Maps Weather API."""
    headers = _auth_headers()
    if headers:
        try:
            params = {
                "api-version": "1.1",
                "query": f"{lat},{lng}",
                "unit": "imperial",
            }
            if "subscription-key" in headers:
                params["subscription-key"] = headers.pop("subscription-key")
            resp = http_requests.get(
                f"{_BASE}/weather/currentConditions/json",
                params=params, headers=headers, timeout=10,
            )
            if resp.ok:
                data = resp.json()
                result = data.get("results", [{}])[0]
                temp = result.get("temperature", {})
                wind = result.get("wind", {})
                wind_speed = wind.get("speed", {})
                return {
                    "description": result.get("phrase", "Unknown"),
                    "icon_code": result.get("iconCode"),
                    "temperature_f": temp.get("value"),
                    "temperature_unit": temp.get("unit", "F"),
                    "feels_like_f": result.get("realFeelTemperature", {}).get("value"),
                    "humidity": result.get("relativeHumidity"),
                    "wind_speed_mph": wind_speed.get("value"),
                    "wind_direction": wind.get("direction", {}).get("localizedDescription", ""),
                    "visibility_miles": result.get("visibility", {}).get("value"),
                    "uv_index": result.get("uvIndex"),
                    "cloud_cover": result.get("cloudCover"),
                    "has_precipitation": result.get("hasPrecipitation", False),
                    "precipitation_type": result.get("precipitationType"),
                    "observation_time": result.get("dateTime"),
                    "source": "azure_maps_weather",
                }
            else:
                print(f"[AzureMaps] Weather API {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"[AzureMaps] Weather API failed: {e}")

    return _mock_weather(lat, lng)


def get_weather_along_route(origin: tuple, destination: tuple, num_points: int = 5) -> list[dict]:
    """Get weather conditions at multiple points along a route."""
    points = []
    for i in range(num_points):
        t = i / max(num_points - 1, 1)
        lat = origin[0] + (destination[0] - origin[0]) * t
        lng = origin[1] + (destination[1] - origin[1]) * t
        weather = get_current_weather(lat, lng)
        weather["route_position"] = round(t * 100, 1)
        weather["lat"] = round(lat, 4)
        weather["lng"] = round(lng, 4)
        points.append(weather)
    return points


def get_weather_forecast(lat: float, lng: float, duration_hours: int = 12) -> dict:
    """Get hourly weather forecast for a location using Azure Maps Weather API."""
    headers = _auth_headers()
    if headers:
        try:
            params = {
                "api-version": "1.1",
                "query": f"{lat},{lng}",
                "unit": "imperial",
                "duration": min(duration_hours, 120),
            }
            if "subscription-key" in headers:
                params["subscription-key"] = headers.pop("subscription-key")
            resp = http_requests.get(
                f"{_BASE}/weather/forecast/hourly/json",
                params=params, headers=headers, timeout=10,
            )
            if resp.ok:
                data = resp.json()
                forecasts = data.get("forecasts", [])
                return {
                    "location": {"lat": lat, "lng": lng},
                    "hours": [{
                        "time": f.get("date"),
                        "temperature_f": f.get("temperature", {}).get("value"),
                        "description": f.get("iconPhrase", ""),
                        "icon_code": f.get("iconCode"),
                        "wind_speed_mph": f.get("wind", {}).get("speed", {}).get("value"),
                        "wind_direction": f.get("wind", {}).get("direction", {}).get("localizedDescription", ""),
                        "precipitation_probability": f.get("precipitationProbability"),
                        "rain_mm": f.get("rain", {}).get("value", 0),
                        "snow_mm": f.get("snow", {}).get("value", 0),
                        "visibility_miles": f.get("visibility", {}).get("value"),
                        "cloud_cover": f.get("cloudCover"),
                    } for f in forecasts],
                    "source": "azure_maps_weather",
                }
            else:
                print(f"[AzureMaps] Forecast API {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            print(f"[AzureMaps] Forecast API failed: {e}")

    return {"location": {"lat": lat, "lng": lng}, "hours": [], "source": "mock"}


# ═══════════════════════════════════════════════════════════════
#  GEOCODING
# ═══════════════════════════════════════════════════════════════

def geocode(address: str) -> dict:
    """Geocode an address. Falls back to None."""
    headers = _auth_headers()
    if headers:
        try:
            params = {"api-version": "1.0", "query": address}
            if "subscription-key" in headers:
                params["subscription-key"] = headers.pop("subscription-key")
            resp = http_requests.get(
                f"{_BASE}/search/address/json",
                params=params, headers=headers, timeout=10,
            )
            if resp.ok:
                data = resp.json()
                pos = data["results"][0]["position"]
                return {"lat": pos["lat"], "lng": pos["lon"]}
        except Exception:
            pass
    return None


# ═══════════════════════════════════════════════════════════════
#  LOCAL FALLBACKS
# ═══════════════════════════════════════════════════════════════

def _haversine(lat1, lon1, lat2, lon2):
    R = 3959  # miles
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))


def _estimate_route(origin, destination, waypoints=None):
    dist = _haversine(origin[0], origin[1], destination[0], destination[1])
    road_factor = 1.3
    distance_miles = dist * road_factor
    avg_speed = 55  # mph
    duration_min = (distance_miles / avg_speed) * 60

    n = max(int(distance_miles / 50), 5)
    points = []
    for i in range(n + 1):
        t = i / n
        lat = origin[0] + (destination[0] - origin[0]) * t
        lng = origin[1] + (destination[1] - origin[1]) * t
        offset = math.sin(t * math.pi) * 0.3
        lat += offset * (0.5 if destination[1] > origin[1] else -0.5)
        points.append({"lat": round(lat, 6), "lng": round(lng, 6)})

    return {
        "distance_miles": round(distance_miles, 1),
        "distance_km": round(distance_miles * 1.60934, 1),
        "duration_min": round(duration_min, 0),
        "traffic_delay_min": 0,
        "points": points,
        "source": "local_estimate",
    }


def _mock_weather(lat, lng):
    """Generate reasonable mock weather based on latitude."""
    import random
    base_temp = 75 - abs(lat - 35) * 1.5 + random.uniform(-5, 5)
    conditions = ["Clear", "Partly Cloudy", "Mostly Cloudy", "Light Rain", "Overcast", "Sunny"]
    return {
        "description": random.choice(conditions),
        "icon_code": None,
        "temperature_f": round(base_temp, 1),
        "temperature_unit": "F",
        "feels_like_f": round(base_temp - random.uniform(0, 4), 1),
        "humidity": random.randint(30, 85),
        "wind_speed_mph": round(random.uniform(3, 22), 1),
        "wind_direction": random.choice(["N", "NE", "E", "SE", "S", "SW", "W", "NW"]),
        "visibility_miles": round(random.uniform(5, 10), 1),
        "uv_index": random.randint(1, 9),
        "cloud_cover": random.randint(0, 100),
        "has_precipitation": random.random() < 0.2,
        "precipitation_type": None,
        "observation_time": None,
        "source": "mock",
    }


def _mock_alternatives(origin, destination):
    """Generate synthetic alternative routes when Azure Maps is unavailable."""
    base = _estimate_route(origin, destination)
    base_miles = base["distance_miles"]
    base_min = base["duration_min"]
    return [
        {
            "name": "Fastest Route",
            "distance_miles": round(base_miles * 1.05, 1),
            "distance_km": round(base_miles * 1.05 * 1.60934, 1),
            "duration_min": round(base_min * 0.95),
            "traffic_delay_min": 0,
            "points": [],
            "source": "mock",
        },
        {
            "name": "Shortest Distance",
            "distance_miles": round(base_miles * 0.92, 1),
            "distance_km": round(base_miles * 0.92 * 1.60934, 1),
            "duration_min": round(base_min * 1.08),
            "traffic_delay_min": 0,
            "points": [],
            "source": "mock",
        },
    ]

