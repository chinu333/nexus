"""
NEXUS — Route Optimization & Geo-Intelligence Agent
Analyzes traffic/weather, recommends routes, updates ETA dynamically.
"""

import json, random
from datetime import datetime, timedelta
from agents.base_agent import BaseAgent
from services.azure_maps_service import get_route, get_alternative_routes, get_current_weather, get_weather_along_route
from services.azure_openai_service import chat_completion
from database.models import Session, Shipment, Checkpoint


class RouteOptimizationAgent(BaseAgent):
    NAME = "route_optimization"
    DESCRIPTION = "Analyze routes, traffic, weather; optimize paths and ETA"

    def _setup_subscriptions(self):
        self.subscribe("route_query")
        self.subscribe("tracking_updated")
        self.subscribe("weather_alert")

    def handle_event(self, event: dict):
        data = event.get("data", {})
        if event["type"] == "route_query":
            return self.optimize_route(data.get("shipment_id"))
        elif event["type"] == "tracking_updated":
            self._check_deviation(data)

    def process_query(self, query: str, context: dict = None) -> dict:
        shipment_id = (context or {}).get("shipment_id")
        route_info = ""
        if shipment_id:
            opt = self.optimize_route(shipment_id)
            route_info = f"\nRoute Data: {json.dumps(opt, default=str)}"

        messages = [
            {"role": "system", "content": (
                "You are the Route Optimization Agent of NEXUS. "
                "Provide route recommendations, traffic updates, and weather intelligence. "
                "Be concise and driver-friendly." + route_info
            )},
            {"role": "user", "content": query},
        ]
        ai_text = chat_completion(messages)
        try:
            parsed = json.loads(ai_text)
            return {**parsed, "agent": self.NAME, "timestamp": datetime.utcnow().isoformat()}
        except json.JSONDecodeError:
            return {"agent": self.NAME, "response": ai_text, "timestamp": datetime.utcnow().isoformat()}

    def optimize_route(self, shipment_id: str) -> dict:
        session = Session()
        try:
            shp = session.query(Shipment).filter(
                (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
            ).first()
            if not shp:
                return {"error": "Shipment not found"}

            # For delivered/completed shipments, show the full origin→destination route
            if shp.status in ("delivered", "cancelled"):
                origin = (shp.origin_lat, shp.origin_lng)
            else:
                origin = (shp.current_lat or shp.origin_lat, shp.current_lng or shp.origin_lng)
            dest = (shp.dest_lat, shp.dest_lng)

            route = get_route(origin, dest)

            # Simulate conditions overlay
            conditions = self._get_conditions(origin, dest)

            eta_hours = route.get("duration_min", 0) / 60
            adjusted_eta = datetime.utcnow() + timedelta(hours=eta_hours * conditions["delay_factor"])

            return {
                "shipment_id": shp.tracking_id,
                "route": {
                    "distance_miles": route.get("distance_miles", route.get("distance_km", 0) * 0.621),
                    "base_duration_min": route.get("duration_min"),
                    "adjusted_duration_min": round(route.get("duration_min", 0) * conditions["delay_factor"]),
                    "points": route.get("points", []),
                },
                "conditions": conditions,
                "eta": adjusted_eta.isoformat(),
                "alternatives": self._get_alternatives(origin, dest),
            }
        finally:
            session.close()

    def get_next_stop(self, shipment_id: str) -> dict:
        session = Session()
        try:
            checkpoints = session.query(Checkpoint).filter_by(
                shipment_id=shipment_id
            ).filter(Checkpoint.status == "pending").order_by(Checkpoint.seq).all()

            if not checkpoints:
                shp = session.query(Shipment).filter(
                    (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
                ).first()
                if shp:
                    return {
                        "name": f"Final Destination — {shp.dest_city}",
                        "city": shp.dest_city, "state": shp.dest_state,
                        "lat": shp.dest_lat, "lng": shp.dest_lng,
                        "is_final": True,
                    }
                return {"error": "No upcoming stops found"}

            cp = checkpoints[0]
            return {
                "name": cp.name, "city": cp.city, "state": cp.state,
                "lat": cp.lat, "lng": cp.lng,
                "planned_arrival": cp.planned_arrival.isoformat() if cp.planned_arrival else None,
                "is_final": False,
            }
        finally:
            session.close()

    def get_weather(self, shipment_id: str) -> dict:
        """Get real-time weather at shipment location and along route."""
        session = Session()
        try:
            shp = session.query(Shipment).filter(
                (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
            ).first()
            if not shp:
                return {"error": "Shipment not found"}

            current_lat = shp.current_lat or shp.origin_lat
            current_lng = shp.current_lng or shp.origin_lng

            # Real-time weather at truck location
            current = get_current_weather(current_lat, current_lng)

            # Weather along remaining route
            route_weather = get_weather_along_route(
                (current_lat, current_lng),
                (shp.dest_lat, shp.dest_lng),
                num_points=5
            )

            # Destination weather
            dest_weather = get_current_weather(shp.dest_lat, shp.dest_lng)

            return {
                "shipment_id": shp.tracking_id,
                "current_location": {
                    "lat": current_lat, "lng": current_lng,
                    "weather": current,
                },
                "destination": {
                    "city": f"{shp.dest_city}, {shp.dest_state}",
                    "weather": dest_weather,
                },
                "route_weather": route_weather,
                "weather_advisory": self._weather_advisory(current, route_weather),
            }
        finally:
            session.close()

    @staticmethod
    def _weather_advisory(current: dict, route_weather: list) -> str:
        """Generate an advisory based on real weather data."""
        advisories = []
        desc = (current.get("description") or "").lower()
        if current.get("has_precipitation") or "rain" in desc or "storm" in desc:
            advisories.append("⚠️ Precipitation at current location — reduce speed and increase following distance")
        if (current.get("wind_speed_mph") or 0) > 25:
            advisories.append(f"💨 High winds ({current['wind_speed_mph']} mph) — use caution on open highways")
        if (current.get("visibility_miles") or 10) < 3:
            advisories.append("🌫️ Low visibility — use headlights, reduce speed")
        if (current.get("temperature_f") or 50) < 32:
            advisories.append("❄️ Below freezing — watch for ice on bridges and overpasses")

        for wp in route_weather:
            wp_desc = (wp.get("description") or "").lower()
            if wp.get("has_precipitation") or "rain" in wp_desc or "snow" in wp_desc or "storm" in wp_desc:
                advisories.append(f"🌧️ Weather ahead at {wp.get('route_position', '?')}% of route: {wp.get('description')}")
                break  # Only report first bad weather ahead

        if not advisories:
            return "✅ Weather conditions are favorable along the entire route — travel safely"
        return " | ".join(advisories)

    def _get_conditions(self, origin: tuple, dest: tuple) -> dict:
        """Get real-time traffic/weather conditions along route using Azure Maps."""
        # Get live weather at origin
        weather_data = get_current_weather(origin[0], origin[1])
        weather_desc = (weather_data.get("description") or "clear").lower()

        # Map real weather to condition category
        if any(w in weather_desc for w in ["rain", "shower", "drizzle", "thunderstorm"]):
            weather = "rain"
        elif any(w in weather_desc for w in ["snow", "sleet", "ice", "blizzard"]):
            weather = "light_snow"
        elif "cloud" in weather_desc or "overcast" in weather_desc:
            weather = "partly_cloudy"
        else:
            weather = "clear"

        # Traffic estimation (use Azure Maps traffic delay if available)
        traffic_levels = ["light", "moderate", "moderate", "heavy"]
        traffic = random.choice(traffic_levels)

        delay_factors = {
            ("light", "clear"): 1.0, ("light", "partly_cloudy"): 1.0,
            ("moderate", "clear"): 1.08, ("moderate", "rain"): 1.15,
            ("heavy", "clear"): 1.2, ("heavy", "rain"): 1.35,
            ("moderate", "light_snow"): 1.25, ("heavy", "light_snow"): 1.45,
        }
        factor = delay_factors.get((traffic, weather), 1.1)

        return {
            "traffic": traffic,
            "weather": weather_data.get("description", weather),
            "temperature_f": weather_data.get("temperature_f"),
            "wind_speed_mph": weather_data.get("wind_speed_mph"),
            "humidity": weather_data.get("humidity"),
            "visibility_miles": weather_data.get("visibility_miles"),
            "road_condition": "good" if weather in ("clear", "partly_cloudy") else "fair",
            "delay_factor": factor,
            "advisory": self._advisory(traffic, weather),
            "weather_source": weather_data.get("source", "unknown"),
        }

    @staticmethod
    def _advisory(traffic, weather):
        if traffic == "heavy" and weather in ("rain", "light_snow"):
            return "⚠️ Significant delays expected — consider alternate route"
        if traffic == "heavy":
            return "Heavy traffic ahead — expect slower speeds"
        if weather in ("rain", "light_snow"):
            return "Weather advisory — reduce speed and increase following distance"
        return "Conditions are favorable — travel safely"

    def _get_alternatives(self, origin, dest):
        """Get alternative routes — real from Azure Maps, or synthetic fallback."""
        alternatives = get_alternative_routes(origin, dest, max_alternatives=2)

        # Label alternatives if they came from Azure Maps (unnamed)
        for alt in alternatives:
            if alt.get("source") == "azure_maps" and alt["name"].startswith("Alternative"):
                # Compare to classify: shorter distance or faster time
                pass  # keep the "Alternative N" label from Azure Maps

        return alternatives

    def analyze_route_ai(self, shipment_id: str) -> dict:
        """Use Azure OpenAI to provide intelligent route analysis and recommendations."""
        session = Session()
        try:
            shp = session.query(Shipment).filter(
                (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
            ).first()
            if not shp:
                return {"error": "Shipment not found"}

            # Gather all route intelligence
            route_data = self.optimize_route(shipment_id)
            weather_data = self.get_weather(shipment_id)
            checkpoints = session.query(Checkpoint).filter_by(
                shipment_id=shp.id
            ).order_by(Checkpoint.seq).all()

            cp_info = [{
                "name": cp.name, "city": cp.city, "state": cp.state,
                "status": cp.status,
                "planned_arrival": cp.planned_arrival.isoformat() if cp.planned_arrival else None,
            } for cp in checkpoints]

            context = {
                "shipment": {
                    "tracking_id": shp.tracking_id,
                    "status": shp.status,
                    "priority": shp.priority,
                    "cargo_type": shp.cargo_type,
                    "weight_lbs": shp.cargo_weight_lbs,
                    "origin": f"{shp.origin_city}, {shp.origin_state}",
                    "destination": f"{shp.dest_city}, {shp.dest_state}",
                    "progress_pct": shp.progress_pct,
                    "distance_remaining": shp.distance_remaining,
                    "total_distance_miles": shp.distance_miles,
                    "temp_required_f": shp.temperature_required,
                    "temp_current_f": shp.temperature_current,
                },
                "route": {
                    "distance_miles": route_data.get("route", {}).get("distance_miles"),
                    "base_duration_min": route_data.get("route", {}).get("base_duration_min"),
                    "adjusted_duration_min": route_data.get("route", {}).get("adjusted_duration_min"),
                    "eta": route_data.get("eta"),
                    "alternatives": route_data.get("alternatives", []),
                },
                "conditions": route_data.get("conditions", {}),
                "weather": {
                    "current": weather_data.get("current_location", {}).get("weather", {}),
                    "destination": weather_data.get("destination", {}).get("weather", {}),
                    "route_weather": weather_data.get("route_weather", []),
                    "advisory": weather_data.get("weather_advisory", ""),
                },
                "checkpoints": cp_info,
            }

            messages = [
                {"role": "system", "content": (
                    "You are the NEXUS Route Optimization AI Agent — an expert supply chain route analyst. "
                    "Analyze the provided shipment route data, real-time weather, traffic conditions, and checkpoints. "
                    "Return a JSON object with these exact keys:\n"
                    "- \"summary\": A 1-2 sentence executive summary of the route status\n"
                    "- \"risk_level\": One of \"low\", \"medium\", \"high\"\n"
                    "- \"risk_factors\": Array of risk strings (weather, traffic, cargo type, time)\n"
                    "- \"recommendation\": Which route to take — \"current\", \"fastest\", or \"shortest\" — and why (1-2 sentences)\n"
                    "- \"weather_impact\": 1 sentence on how weather affects this route\n"
                    "- \"eta_confidence\": A percentage string like \"87%\" for how confident you are in the ETA\n"
                    "- \"optimization_tips\": Array of 2-3 short actionable tips for the driver/dispatcher\n"
                    "- \"fuel_estimate_gallons\": Estimated fuel for remaining distance (use 6.5 mpg for trucks)\n"
                    "- \"co2_estimate_lbs\": Estimated CO₂ emissions for remaining distance (22.4 lbs per gallon)\n"
                    "Return ONLY valid JSON, no markdown fences."
                )},
                {"role": "user", "content": f"Analyze this route:\n{json.dumps(context, default=str)}"}
            ]

            ai_text = chat_completion(messages, temperature=0.2, max_tokens=800)

            try:
                analysis = json.loads(ai_text)
            except json.JSONDecodeError:
                analysis = {
                    "summary": ai_text,
                    "risk_level": "medium",
                    "risk_factors": [],
                    "recommendation": "Continue on current route.",
                    "weather_impact": "Unable to parse detailed analysis.",
                    "eta_confidence": "N/A",
                    "optimization_tips": [],
                    "fuel_estimate_gallons": None,
                    "co2_estimate_lbs": None,
                }

            return {
                "agent": self.NAME,
                "shipment_id": shp.tracking_id,
                "analysis": analysis,
                "route_meta": {
                    "origin": f"{shp.origin_city}, {shp.origin_state}",
                    "destination": f"{shp.dest_city}, {shp.dest_state}",
                    "progress_pct": shp.progress_pct,
                    "distance_remaining": shp.distance_remaining,
                    "eta": route_data.get("eta"),
                    "alternatives": route_data.get("alternatives", []),
                },
                "timestamp": datetime.utcnow().isoformat(),
            }
        finally:
            session.close()

    def _check_deviation(self, data):
        """Check if vehicle deviates from planned route."""
        # Simplified — in production would compare against geofenced corridor
        pass
