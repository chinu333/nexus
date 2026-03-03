"""
NEXUS — API Routes
RESTful endpoints for the Supply Chain Intelligence Platform.
"""

from flask import Blueprint, jsonify, request
from database.models import Session, Shipment, Driver, Vehicle, Notification, TrackingEvent

api = Blueprint("api", __name__, url_prefix="/api")


def _get_orchestrator():
    from flask import current_app
    return current_app.config.get("ORCHESTRATOR")


# ── Shipments ────────────────────────────────────────────────────────────────

@api.route("/shipments")
def list_shipments():
    status = request.args.get("status")
    search = request.args.get("search", "").strip()
    limit = min(int(request.args.get("limit", 100)), 500)

    session = Session()
    try:
        q = session.query(Shipment)
        if status:
            q = q.filter(Shipment.status == status)
        if search:
            q = q.filter(
                (Shipment.tracking_id.ilike(f"%{search}%")) |
                (Shipment.origin_city.ilike(f"%{search}%")) |
                (Shipment.dest_city.ilike(f"%{search}%")) |
                (Shipment.shipper_name.ilike(f"%{search}%")) |
                (Shipment.cargo_type.ilike(f"%{search}%"))
            )
        shipments = q.order_by(Shipment.updated_at.desc()).limit(limit).all()
        return jsonify([s.to_dict() for s in shipments])
    finally:
        session.close()


@api.route("/shipments/next-id")
def next_shipment_id():
    """Return the next available tracking ID in NXS-2026-XXXX format."""
    session = Session()
    try:
        from sqlalchemy import func
        max_id = session.query(func.max(Shipment.tracking_id)).scalar()
        if max_id:
            seq = int(max_id.split("-")[-1]) + 1
        else:
            seq = 1
        next_tracking = f"NXS-2026-{seq:04d}"
        next_internal = f"SHP-{seq:04d}"
        return jsonify({"tracking_id": next_tracking, "internal_id": next_internal, "seq": seq})
    finally:
        session.close()


@api.route("/shipments/<shipment_id>")
def get_shipment(shipment_id):
    orch = _get_orchestrator()
    agent = orch.get_agent("shipment_tracking")
    result = agent.get_shipment_status(shipment_id)
    return jsonify(result)


@api.route("/shipments/<shipment_id>/eta")
def get_shipment_eta(shipment_id):
    orch = _get_orchestrator()
    agent = orch.get_agent("shipment_tracking")
    result = agent.predict_eta(shipment_id)
    return jsonify(result)


@api.route("/shipments/<shipment_id>/route")
def get_shipment_route(shipment_id):
    orch = _get_orchestrator()
    agent = orch.get_agent("route_optimization")
    result = agent.optimize_route(shipment_id)
    return jsonify(result)


@api.route("/shipments/<shipment_id>/next-stop")
def get_next_stop(shipment_id):
    orch = _get_orchestrator()
    agent = orch.get_agent("route_optimization")
    result = agent.get_next_stop(shipment_id)
    return jsonify(result)


@api.route("/shipments/<shipment_id>/weather")
def get_shipment_weather(shipment_id):
    """Get real-time weather at the shipment location and along its route."""
    orch = _get_orchestrator()
    agent = orch.get_agent("route_optimization")
    result = agent.get_weather(shipment_id)
    return jsonify(result)


@api.route("/shipments/<shipment_id>/route-analysis")
def get_route_analysis(shipment_id):
    """AI-powered route analysis using Azure OpenAI — weather, risk, recommendations."""
    orch = _get_orchestrator()
    agent = orch.get_agent("route_optimization")
    result = agent.analyze_route_ai(shipment_id)
    return jsonify(result)


# ── Drivers ──────────────────────────────────────────────────────────────────

@api.route("/drivers")
def list_drivers():
    session = Session()
    try:
        drivers = session.query(Driver).all()
        return jsonify([d.to_dict() for d in drivers])
    finally:
        session.close()


@api.route("/drivers/<driver_id>")
def get_driver(driver_id):
    session = Session()
    try:
        driver = session.query(Driver).get(driver_id)
        if not driver:
            return jsonify({"error": "not found"}), 404
        return jsonify(driver.to_dict())
    finally:
        session.close()


# ── Voice / Chat ─────────────────────────────────────────────────────────────

@api.route("/voice/command", methods=["POST"])
def voice_command():
    data = request.json or {}
    text = data.get("text", "")
    shipment_id = data.get("shipment_id")
    orch = _get_orchestrator()
    agent = orch.get_agent("driver_voice")
    result = agent.process_text_command(text, shipment_id)
    return jsonify(result)


@api.route("/agents/query", methods=["POST"])
def agent_query():
    data = request.json or {}
    query = data.get("query", "")
    context = data.get("context", {})
    orch = _get_orchestrator()
    result = orch.route_query(query, context)
    return jsonify(result)


@api.route("/agents/info")
def agents_info():
    orch = _get_orchestrator()
    return jsonify(orch.get_all_agents_info())


# ── Notifications ────────────────────────────────────────────────────────────

@api.route("/notifications")
def list_notifications():
    unread = request.args.get("unread", "false").lower() == "true"
    limit = int(request.args.get("limit", 50))
    orch = _get_orchestrator()
    agent = orch.get_agent("notification")
    return jsonify(agent.get_notifications(limit=limit, unread_only=unread))


@api.route("/notifications/count")
def notification_count():
    orch = _get_orchestrator()
    agent = orch.get_agent("notification")
    return jsonify({"unread": agent.get_unread_count()})


@api.route("/notifications/<int:notif_id>/acknowledge", methods=["POST"])
def acknowledge_notification(notif_id):
    orch = _get_orchestrator()
    agent = orch.get_agent("notification")
    ok = agent.acknowledge(notif_id)
    return jsonify({"success": ok})


@api.route("/notifications/triage")
def notification_triage():
    """AI-powered notification triage — group, prioritize, and summarize alerts."""
    orch = _get_orchestrator()
    agent = orch.get_agent("notification")
    return jsonify(agent.triage_notifications())


# ── Dashboard / Analytics ────────────────────────────────────────────────────

@api.route("/dashboard/kpis")
def dashboard_kpis():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_kpis())


@api.route("/dashboard/fleet")
def fleet_positions():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_fleet_positions())


@api.route("/dashboard/status-breakdown")
def status_breakdown():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_status_breakdown())


@api.route("/dashboard/priority-breakdown")
def priority_breakdown():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_priority_breakdown())


@api.route("/dashboard/recent-events")
def recent_events():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_recent_events())


@api.route("/dashboard/hourly-trend")
def hourly_trend():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_hourly_trend())


@api.route("/dashboard/cargo-distribution")
def cargo_distribution():
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.get_cargo_distribution())


@api.route("/dashboard/shift-briefing")
def shift_briefing():
    """AI-powered shift briefing — fleet summary, risks, priorities."""
    orch = _get_orchestrator()
    agent = orch.get_agent("dashboard")
    return jsonify(agent.generate_shift_briefing())


# ── Weather (Azure Maps) ────────────────────────────────────────────────────────

@api.route("/weather/current")
def weather_current():
    """Get real-time weather at a coordinate or a shipment's location."""
    from services.azure_maps_service import get_current_weather
    lat = request.args.get("lat", type=float)
    lng = request.args.get("lng", type=float)
    shipment_id = request.args.get("shipment_id")

    if shipment_id and (lat is None or lng is None):
        session = Session()
        try:
            shp = session.query(Shipment).filter(
                (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
            ).first()
            if shp:
                lat = shp.current_lat or shp.origin_lat
                lng = shp.current_lng or shp.origin_lng
        finally:
            session.close()

    if lat is None or lng is None:
        return jsonify({"error": "Provide lat/lng or shipment_id"}), 400

    return jsonify(get_current_weather(lat, lng))


@api.route("/weather/route/<shipment_id>")
def weather_along_route(shipment_id):
    """Get weather conditions at multiple points along a shipment's route."""
    from services.azure_maps_service import get_weather_along_route
    session = Session()
    try:
        shp = session.query(Shipment).filter(
            (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
        ).first()
        if not shp:
            return jsonify({"error": "Shipment not found"}), 404

        origin = (shp.current_lat or shp.origin_lat, shp.current_lng or shp.origin_lng)
        dest = (shp.dest_lat, shp.dest_lng)
        num_points = request.args.get("points", 5, type=int)
        return jsonify(get_weather_along_route(origin, dest, num_points))
    finally:
        session.close()


@api.route("/weather/forecast")
def weather_forecast():
    """Get hourly weather forecast for a location."""
    from services.azure_maps_service import get_weather_forecast
    lat = request.args.get("lat", type=float)
    lng = request.args.get("lng", type=float)
    hours = request.args.get("hours", 12, type=int)

    if lat is None or lng is None:
        return jsonify({"error": "Provide lat and lng"}), 400

    return jsonify(get_weather_forecast(lat, lng, hours))


# ── Delays ───────────────────────────────────────────────────────────────────

@api.route("/delays")
def delays():
    orch = _get_orchestrator()
    agent = orch.get_agent("shipment_tracking")
    return jsonify(agent.detect_delays())


# ── Shipment Creation ────────────────────────────────────────────────────────

@api.route("/reference/cities")
def reference_cities():
    """Return the list of available cities with coordinates."""
    from database.seed_data import CITIES
    return jsonify([{"city": c[0], "state": c[1], "lat": c[2], "lng": c[3]} for c in CITIES])


@api.route("/reference/options")
def reference_options():
    """Return dropdown options for the new-shipment form."""
    from database.seed_data import CARGO_TYPES, COMPANIES
    return jsonify({
        "cargo_types": CARGO_TYPES,
        "companies": COMPANIES,
        "priorities": ["low", "medium", "high", "critical"],
    })


@api.route("/shipments", methods=["POST"])
def create_shipment():
    """Create a new shipment from the intake form."""
    import math, random
    from datetime import datetime, timedelta

    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    session = Session()
    try:
        # Generate IDs
        from sqlalchemy import func
        max_id = session.query(func.max(Shipment.tracking_id)).scalar()
        seq = int(max_id.split("-")[-1]) + 1 if max_id else 1
        tracking_id = f"NXS-2026-{seq:04d}"
        internal_id = f"SHP-{seq:04d}"

        # Look up city coords
        from database.seed_data import CITIES
        city_map = {f"{c[0]}, {c[1]}": c for c in CITIES}
        origin_key = data.get("origin", "")
        dest_key = data.get("destination", "")
        origin = city_map.get(origin_key)
        dest = city_map.get(dest_key)
        if not origin or not dest:
            return jsonify({"error": "Invalid origin or destination city"}), 400

        # Compute distance
        dlat = dest[2] - origin[2]
        dlng = dest[3] - origin[3]
        dist = math.sqrt(dlat**2 + dlng**2) * 54.6
        distance_miles = round(dist * random.uniform(1.1, 1.4), 1)

        hours_total = distance_miles / random.uniform(45, 60)
        now = datetime.utcnow()
        sched_pickup = now + timedelta(hours=float(data.get("pickup_hours", 2)))
        est_delivery = sched_pickup + timedelta(hours=hours_total)

        # Assign a random available driver and vehicle
        driver = session.query(Driver).filter(Driver.status == "available").first()
        vehicle = session.query(Vehicle).filter(Vehicle.status == "active").first()

        needs_temp = data.get("cargo_type", "") in ["Fresh Produce", "Frozen Foods", "Pharmaceuticals", "Medical Supplies", "Beverages"]
        temp_req = round(random.uniform(32, 45), 1) if needs_temp else None

        shipment = Shipment(
            id=internal_id,
            tracking_id=tracking_id,
            driver_id=driver.id if driver else None,
            vehicle_id=vehicle.id if vehicle else None,
            status="scheduled",
            priority=data.get("priority", "medium"),
            origin_city=origin[0], origin_state=origin[1],
            origin_lat=origin[2], origin_lng=origin[3],
            origin_address=f"{random.randint(100,9999)} Commerce Blvd",
            dest_city=dest[0], dest_state=dest[1],
            dest_lat=dest[2], dest_lng=dest[3],
            dest_address=f"{random.randint(100,9999)} Trade Pkwy",
            current_lat=origin[2], current_lng=origin[3],
            heading=0, speed_mph=0,
            shipper_name=data.get("shipper", "Unknown Shipper"),
            receiver_name=data.get("receiver", "Unknown Receiver"),
            shipper_contact=f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
            receiver_contact=f"({random.randint(200,999)}) {random.randint(200,999)}-{random.randint(1000,9999)}",
            cargo_type=data.get("cargo_type", "General Goods"),
            cargo_description=f"New shipment — {data.get('cargo_type', 'general')} cargo",
            cargo_weight_lbs=float(data.get("weight_lbs", random.randint(5000, 40000))),
            pallet_count=int(data.get("pallet_count", random.randint(1, 26))),
            is_hazmat=data.get("is_hazmat", False),
            temperature_required=temp_req,
            temperature_current=round(temp_req + random.uniform(-1, 1), 1) if temp_req else None,
            scheduled_pickup=sched_pickup,
            estimated_delivery=est_delivery,
            distance_miles=distance_miles,
            distance_remaining=distance_miles,
            progress_pct=0,
            fuel_consumed_gal=0,
            created_at=now,
            updated_at=now,
        )

        session.add(shipment)
        session.commit()

        return jsonify({"success": True, "shipment": shipment.to_dict()}), 201

    except Exception as e:
        session.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        session.close()


# ── Search (RAG) ─────────────────────────────────────────────────────────────

@api.route("/search")
def search_knowledge():
    q = request.args.get("q", "")
    from services.azure_search_service import search_knowledge as search_fn
    results = search_fn(q)
    return jsonify(results)
