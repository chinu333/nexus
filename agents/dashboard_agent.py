"""
NEXUS — Control Tower Dashboard Agent
Provides real-time KPIs, analytics, and aggregated fleet intelligence.
"""

import json
from datetime import datetime, timedelta
from agents.base_agent import BaseAgent
from database.models import Session, Shipment, Notification, TrackingEvent, Driver
from sqlalchemy import func


class DashboardAgent(BaseAgent):
    NAME = "dashboard"
    DESCRIPTION = "Real-time KPIs, fleet analytics, and control tower intelligence"

    def _setup_subscriptions(self):
        self.subscribe("kpi_request")

    def process_query(self, query: str, context: dict = None) -> dict:
        from services.azure_openai_service import chat_completion
        kpis = self.get_kpis()
        messages = [
            {"role": "system", "content": (
                "You are the Dashboard Agent of NEXUS supply chain platform. "
                "Provide fleet analytics and KPI insights. "
                f"Current KPIs: {json.dumps(kpis)}"
            )},
            {"role": "user", "content": query},
        ]
        ai_text = chat_completion(messages)
        try:
            parsed = json.loads(ai_text)
            return {**parsed, "agent": self.NAME, "timestamp": datetime.utcnow().isoformat()}
        except json.JSONDecodeError:
            return {"agent": self.NAME, "response": ai_text, "timestamp": datetime.utcnow().isoformat()}

    def get_kpis(self) -> dict:
        session = Session()
        try:
            total = session.query(Shipment).count()
            in_transit = session.query(Shipment).filter(Shipment.status.in_(["in_transit", "picked_up"])).count()
            delivered = session.query(Shipment).filter_by(status="delivered").count()
            delayed = session.query(Shipment).filter_by(status="delayed").count()
            exceptions = session.query(Shipment).filter_by(status="exception").count()
            scheduled = session.query(Shipment).filter_by(status="scheduled").count()

            on_time_rate = round((delivered / max(delivered + delayed, 1)) * 100, 1) if total > 0 else 0

            avg_progress = session.query(func.avg(Shipment.progress_pct)).filter(
                Shipment.status.in_(["in_transit", "delayed"])
            ).scalar() or 0

            active_drivers = session.query(Driver).filter_by(status="driving").count()
            total_drivers = session.query(Driver).count()

            unread_alerts = session.query(Notification).filter_by(acknowledged=False).count()
            critical_alerts = session.query(Notification).filter_by(
                severity="critical", acknowledged=False
            ).count()

            total_miles = session.query(func.sum(Shipment.distance_miles)).scalar() or 0
            remaining_miles = session.query(func.sum(Shipment.distance_remaining)).filter(
                Shipment.status.in_(["in_transit", "delayed", "picked_up"])
            ).scalar() or 0

            return {
                "total_shipments": total,
                "in_transit": in_transit,
                "delivered": delivered,
                "delayed": delayed,
                "exceptions": exceptions,
                "scheduled": scheduled,
                "on_time_rate": on_time_rate,
                "avg_progress": round(avg_progress, 1),
                "active_drivers": active_drivers,
                "total_drivers": total_drivers,
                "unread_alerts": unread_alerts,
                "critical_alerts": critical_alerts,
                "total_miles": round(total_miles, 0),
                "remaining_miles": round(remaining_miles, 0),
            }
        finally:
            session.close()

    def get_status_breakdown(self) -> list[dict]:
        session = Session()
        try:
            breakdown = session.query(
                Shipment.status, func.count(Shipment.id)
            ).group_by(Shipment.status).all()
            return [{"status": s, "count": c} for s, c in breakdown]
        finally:
            session.close()

    def get_priority_breakdown(self) -> list[dict]:
        session = Session()
        try:
            breakdown = session.query(
                Shipment.priority, func.count(Shipment.id)
            ).group_by(Shipment.priority).all()
            return [{"priority": p, "count": c} for p, c in breakdown]
        finally:
            session.close()

    def get_recent_events(self, limit=20) -> list[dict]:
        session = Session()
        try:
            events = session.query(TrackingEvent).order_by(
                TrackingEvent.timestamp.desc()
            ).limit(limit).all()
            return [e.to_dict() for e in events]
        finally:
            session.close()

    def get_fleet_positions(self) -> list[dict]:
        session = Session()
        try:
            all_shipments = session.query(Shipment).all()
            results = []
            for s in all_shipments:
                # For delivered shipments, show at destination; others at current/origin
                if s.status == "delivered":
                    lat = s.dest_lat
                    lng = s.dest_lng
                else:
                    lat = s.current_lat or s.origin_lat
                    lng = s.current_lng or s.origin_lng
                if not lat or not lng:
                    continue
                results.append({
                    "shipment_id": s.tracking_id,
                    "lat": lat,
                    "lng": lng,
                    "status": s.status,
                    "heading": s.heading,
                    "speed": s.speed_mph,
                    "origin": f"{s.origin_city}, {s.origin_state}",
                    "destination": f"{s.dest_city}, {s.dest_state}",
                    "driver": s.driver.name if s.driver else "Unassigned",
                    "progress": s.progress_pct,
                    "cargo": s.cargo_type,
                })
            return results
        finally:
            session.close()

    def get_hourly_trend(self) -> list[dict]:
        """Simulated hourly shipment activity for charts."""
        import random
        hours = []
        for h in range(24):
            hours.append({
                "hour": f"{h:02d}:00",
                "deliveries": max(0, int(3 + 4 * abs(12 - h) / 12 * (-1 if h < 6 or h > 20 else 1)) + random.randint(0, 3)),
                "pickups": random.randint(1, 6),
                "exceptions": 1 if random.random() < 0.15 else 0,
            })
        return hours

    def get_cargo_distribution(self) -> list[dict]:
        session = Session()
        try:
            dist = session.query(
                Shipment.cargo_type, func.count(Shipment.id)
            ).group_by(Shipment.cargo_type).order_by(func.count(Shipment.id).desc()).limit(8).all()
            return [{"cargo": c, "count": n} for c, n in dist]
        finally:
            session.close()

    def generate_shift_briefing(self) -> dict:
        """Generate an AI-powered shift briefing summarizing fleet status, risks, and priorities."""
        from services.azure_openai_service import chat_completion

        kpis = self.get_kpis()
        status_breakdown = self.get_status_breakdown()
        priority_breakdown = self.get_priority_breakdown()

        # Gather delayed and exception shipments for detail
        session = Session()
        try:
            problem_shipments = session.query(Shipment).filter(
                Shipment.status.in_(["delayed", "exception"])
            ).all()
            problems = [{
                "tracking_id": s.tracking_id,
                "status": s.status,
                "priority": s.priority,
                "origin": f"{s.origin_city}, {s.origin_state}",
                "destination": f"{s.dest_city}, {s.dest_state}",
                "progress_pct": s.progress_pct,
                "cargo_type": s.cargo_type,
                "driver": s.driver.name if s.driver else "Unassigned",
                "estimated_delivery": s.estimated_delivery.isoformat() if s.estimated_delivery else None,
            } for s in problem_shipments]

            # High-priority shipments currently in transit
            high_priority = session.query(Shipment).filter(
                Shipment.status.in_(["in_transit", "picked_up"]),
                Shipment.priority.in_(["high", "critical"])
            ).all()
            priority_watch = [{
                "tracking_id": s.tracking_id,
                "priority": s.priority,
                "origin": f"{s.origin_city}, {s.origin_state}",
                "destination": f"{s.dest_city}, {s.dest_state}",
                "progress_pct": s.progress_pct,
                "cargo_type": s.cargo_type,
            } for s in high_priority]

            # Recent unacknowledged alerts
            unread_alerts = session.query(Notification).filter_by(
                acknowledged=False
            ).order_by(Notification.created_at.desc()).limit(10).all()
            alerts_summary = [{
                "title": n.title,
                "severity": n.severity,
                "type": n.type,
                "shipment_id": n.shipment_id,
                "message": n.message,
            } for n in unread_alerts]
        finally:
            session.close()

        context = {
            "kpis": kpis,
            "status_breakdown": status_breakdown,
            "priority_breakdown": priority_breakdown,
            "problem_shipments": problems,
            "high_priority_in_transit": priority_watch,
            "unread_alerts": alerts_summary,
        }

        messages = [
            {"role": "system", "content": (
                "You are the NEXUS Shift Briefing AI — a supply chain intelligence analyst. "
                "Generate a concise, actionable shift handoff briefing for the incoming operations team.\n\n"
                "Return a JSON object with these exact keys:\n"
                '- "headline": A bold 1-line summary of fleet health (max 15 words)\n'
                '- "overall_status": One of "green", "yellow", "red" based on fleet health\n'
                '- "summary": 2-3 sentence executive overview of the current state\n'
                '- "critical_actions": Array of 1-4 strings — urgent items requiring immediate attention\n'
                '- "risk_watch": Array of 1-3 strings — things to monitor this shift\n'
                '- "high_priority_shipments": Array of objects with {tracking_id, note} for shipments needing attention\n'
                '- "performance_note": 1 sentence on delivery performance trends\n'
                '- "driver_note": 1 sentence on driver fleet utilization\n'
                "Return ONLY valid JSON, no markdown fences."
            )},
            {"role": "user", "content": f"Generate the shift briefing from this data:\n{json.dumps(context, default=str)}"}
        ]

        ai_text = chat_completion(messages, temperature=0.3, max_tokens=800)

        try:
            briefing = json.loads(ai_text)
        except json.JSONDecodeError:
            briefing = {
                "headline": "Fleet Status Update Available",
                "overall_status": "yellow",
                "summary": ai_text,
                "critical_actions": [],
                "risk_watch": [],
                "high_priority_shipments": [],
                "performance_note": "Unable to parse detailed briefing.",
                "driver_note": "Check driver dashboard for details.",
            }

        return {
            "agent": self.NAME,
            "briefing": briefing,
            "generated_at": datetime.utcnow().isoformat(),
            "kpis": kpis,
        }
