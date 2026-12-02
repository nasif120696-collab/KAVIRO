import json
import logging
import math
import os
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlencode
from urllib.request import Request, urlopen


logger = logging.getLogger(__name__)


class SearchUnavailable(Exception):
    pass


def _google_hospitals(lat, lon, api_key):
    body = json.dumps(
        {
            "includedTypes": ["hospital"],
            "maxResultCount": 20,
            "rankPreference": "DISTANCE",
            "regionCode": "BD",
            "languageCode": "en",
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lon},
                    "radius": 10000,
                }
            },
        }
    ).encode("utf-8")
    request = Request(
        "https://places.googleapis.com/v1/places:searchNearby",
        data=body,
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": "places.displayName,places.location",
        },
    )
    with urlopen(request, timeout=8) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("places", []), list):
        raise ValueError("Google Places response has an invalid places list.")

    elements = []
    for place in payload.get("places", []):
        if not isinstance(place, dict):
            continue
        display_name = place.get("displayName")
        location = place.get("location")
        name = display_name.get("text") if isinstance(display_name, dict) else None
        if not isinstance(name, str) or not isinstance(location, dict):
            continue
        try:
            place_lat = float(location["latitude"])
            place_lon = float(location["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (
            math.isfinite(place_lat)
            and math.isfinite(place_lon)
            and -90 <= place_lat <= 90
            and -180 <= place_lon <= 180
        ):
            continue
        elements.append(
            {
                "tags": {"name": name},
                "center": {"lat": place_lat, "lon": place_lon},
            }
        )
    return {"elements": elements, "source": "Google Maps"}


def _openstreetmap_hospitals(lat, lon):
    providers = (
        ("https://overpass.openstreetmap.fr/api/interpreter", "GET", 5, 3000, 5),
        ("https://overpass-api.de/api/interpreter", "POST", 5, 8000, 5),
        ("https://maps.mail.ru/osm/tools/overpass/api/interpreter", "GET", 5, 8000, 5),
    )
    saw_empty_result = False

    for endpoint, method, timeout, radius, query_timeout in providers:
        query = (
            f'[out:json][timeout:{query_timeout}];nwr["amenity"="hospital"]'
            f"(around:{radius},{lat:.6f},{lon:.6f});out center tags qt;"
        )
        encoded_query = urlencode({"data": query})
        request_url = f"{endpoint}?{encoded_query}" if method == "GET" else endpoint
        body = None if method == "GET" else encoded_query.encode("utf-8")
        request = Request(
            request_url,
            data=body,
            headers={
                "Accept": "application/json",
                "User-Agent": "KAVIRO/1.0",
            },
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.load(response)
            if (
                not isinstance(payload, dict)
                or not isinstance(payload.get("elements"), list)
                or payload.get("remark")
            ):
                raise ValueError("Overpass response has no elements list.")
            if not payload["elements"]:
                saw_empty_result = True
                continue
            return {"elements": payload["elements"], "source": "OpenStreetMap"}
        except (OSError, ValueError) as exc:
            logger.warning("Hospital search provider %s failed: %s", endpoint, exc)

    if saw_empty_result:
        return {"elements": [], "source": "OpenStreetMap"}
    raise SearchUnavailable


def _nearby_hospitals(lat, lon):
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    if api_key:
        try:
            result = _google_hospitals(lat, lon, api_key)
            if result["elements"]:
                return result
        except (OSError, ValueError) as exc:
            logger.warning("Google Places hospital search failed: %s", exc)
    return _openstreetmap_hospitals(lat, lon)


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            if content_length < 1:
                raise ValueError("A JSON request body is required.")
            if content_length > 4096:
                self._send_json(413, {"detail": "Request body is too large."})
                return
            payload = json.loads(self.rfile.read(content_length))
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object.")
            lat_value = payload["lat"]
            lon_value = payload["lon"]
            if isinstance(lat_value, bool) or isinstance(lon_value, bool):
                raise ValueError("Coordinates must be numbers.")
            lat = float(lat_value)
            lon = float(lon_value)
            if (
                not math.isfinite(lat)
                or not math.isfinite(lon)
                or not -90 <= lat <= 90
                or not -180 <= lon <= 180
            ):
                raise ValueError("Coordinates are outside valid ranges.")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"detail": str(exc) or "Invalid request."})
            return

        try:
            result = _nearby_hospitals(lat, lon)
        except SearchUnavailable:
            self._send_json(
                502,
                {"detail": "Nearby hospital search services are unavailable."},
            )
            return
        self._send_json(200, result)
