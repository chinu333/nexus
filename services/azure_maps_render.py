"""Azure Maps raster basemap adapter. Credentials never leave the server."""

from html.parser import HTMLParser
import math

import requests

from config import config
from services.azure_maps_service import _auth_headers

_BASE = "https://atlas.microsoft.com"
_VERSION = "2024-04-01"
_TILESET = "microsoft.base.darkgrey"


class MapRenderError(Exception):
    """A safe, user-facing error; never includes upstream bodies or credentials."""

    def __init__(self, message: str, status: int = 502):
        super().__init__(message)
        self.status = status


def _validate_zoom(zoom: int):
    if not 0 <= zoom <= 22:
        raise ValueError("Zoom must be between 0 and 22.")


def _request(path: str, params: dict):
    if not config.ENABLE_AZURE_MAPS:
        raise MapRenderError("Enable Azure Maps on the server to display the basemap.", 503)
    if not config.AZURE_MAPS_SUBSCRIPTION_KEY and not config.AZURE_MAPS_CLIENT_ID:
        raise MapRenderError("Configure an Azure Maps key or Maps account client ID on the server.", 503)
    headers = _auth_headers()
    if not headers:
        raise MapRenderError("Azure Maps authentication is unavailable. Check the server credentials.", 503)
    try:
        # Fixed service paths and parameters: this is not an arbitrary URL proxy.
        response = requests.get(
            f"{_BASE}{path}",
            params={"api-version": _VERSION, "tilesetId": _TILESET, **params},
            headers=headers, timeout=(3.05, 10), allow_redirects=False,
        )
    except requests.Timeout:
        raise MapRenderError("Azure Maps timed out. Try again.", 504) from None
    except requests.RequestException:
        raise MapRenderError("Azure Maps could not be reached. Check the server connection.") from None

    if response.status_code in (401, 403):
        raise MapRenderError("Azure Maps denied access. Check the key or Maps account permissions.", 503)
    if response.status_code == 429:
        raise MapRenderError("Azure Maps request limit reached. Try again later.", 429)
    if response.status_code != 200:
        raise MapRenderError("Azure Maps could not supply the basemap. Try again later.")
    return response


def get_basemap_tile(zoom: int, x: int, y: int) -> tuple[bytes, str]:
    """Return a 256px PNG and the provider's caching policy; no mock tiles."""
    _validate_zoom(zoom)
    if not (0 <= x < 2 ** zoom and 0 <= y < 2 ** zoom):
        raise ValueError("Tile coordinates are outside the zoom grid.")
    response = _request("/map/tile", {"zoom": zoom, "x": x, "y": y, "tileSize": 256})
    if (response.headers.get("Content-Type", "").split(";")[0].strip() != "image/png"
            or not response.content.startswith(b"\x89PNG\r\n\x1a\n")):
        raise MapRenderError("Azure Maps returned an invalid map tile.")
    return response.content, response.headers.get("Cache-Control", "no-store")


class _AttributionText(HTMLParser):
    """Extract copyright text without rendering provider-supplied HTML."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def get_basemap_attribution(zoom: int, bounds: list[float]) -> list[str]:
    _validate_zoom(zoom)
    if len(bounds) != 4 or not all(math.isfinite(value) for value in bounds):
        raise ValueError("Bounds must contain four finite coordinates.")
    west, south, east, north = bounds
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("Bounds must be southwest and northeast longitude/latitude pairs.")
    response = _request("/map/attribution", {"zoom": zoom, "bounds": ",".join(map(str, bounds))})
    try:
        payload = response.json()
        copyrights = payload.get("copyrights") if isinstance(payload, dict) else None
        if not isinstance(copyrights, list) or not copyrights or not all(isinstance(item, str) for item in copyrights):
            raise ValueError("Invalid copyright list")
        result = []
        for item in copyrights:
            parser = _AttributionText()
            parser.feed(item)
            parser.close()
            text = "".join(parser.parts).strip()
            if text:
                result.append(text)
        if not result:
            raise ValueError("Empty copyright list")
        return result
    except ValueError:
        raise MapRenderError("Azure Maps attribution is unavailable. Try again.") from None