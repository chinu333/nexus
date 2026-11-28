"""Same-origin Azure Maps render endpoints, isolated from database routes."""

from flask import Blueprint, Response, jsonify, request

from services.azure_maps_render import (
    MapRenderError, get_basemap_attribution, get_basemap_tile,
)

maps_api = Blueprint("maps_api", __name__, url_prefix="/api/maps")


@maps_api.errorhandler(MapRenderError)
def render_error(error):
    response = jsonify({"error": str(error)})
    response.status_code = error.status
    response.headers["Cache-Control"] = "no-store"
    return response


@maps_api.errorhandler(ValueError)
def invalid_request(error):
    response = jsonify({"error": "Invalid map coordinates, zoom, or bounds."})
    response.status_code = 400
    response.headers["Cache-Control"] = "no-store"
    return response


@maps_api.get("/tiles/<int:zoom>/<int:x>/<int:y>.png")
def basemap_tile(zoom, x, y):
    content, cache_control = get_basemap_tile(zoom, x, y)
    return Response(content, mimetype="image/png", headers={
        "Cache-Control": cache_control,
        "X-Content-Type-Options": "nosniff",
    })


@maps_api.get("/attribution")
def basemap_attribution():
    zoom = int(request.args.get("zoom", ""))
    bounds = [float(value) for value in request.args.get("bounds", "").split(",")]
    copyrights = get_basemap_attribution(zoom, bounds)
    response = jsonify({"copyrights": copyrights})
    response.headers["Cache-Control"] = "no-store"
    return response