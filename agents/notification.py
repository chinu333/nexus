"""
NEXUS — Notification & Exception Management Agent
Auto-notifies stakeholders, triggers escalations, maintains event log.
"""

import json
from datetime import datetime
from agents.base_agent import BaseAgent
from database.models import Session, Notification, Shipment


class NotificationAgent(BaseAgent):
    NAME = "notification"
    DESCRIPTION = "Notify stakeholders of delays, arrivals, exceptions; manage escalations"

    def _setup_subscriptions(self):
        self.subscribe("status_changed")
        self.subscribe("delay_detected")
        self.subscribe("emergency_alert")
        self.subscribe("tracking_updated")

    def handle_event(self, event: dict):
        data = event.get("data", {})
        etype = event.get("type")

        if etype == "status_changed":
            self._on_status_change(data)
        elif etype == "delay_detected":
            self._on_delay(data)
        elif etype == "emergency_alert":
            self._on_emergency(data)

    def process_query(self, query: str, context: dict = None) -> dict:
        from services.azure_openai_service import chat_completion
        messages = [
            {"role": "system", "content": (
                "You are the Notification Agent of NEXUS. "
                "Assist with notification management, escalation policies, and event logs."
            )},
            {"role": "user", "content": query},
        ]
        ai_text = chat_completion(messages)
        try:
            parsed = json.loads(ai_text)
            return {**parsed, "agent": self.NAME, "timestamp": datetime.utcnow().isoformat()}
        except json.JSONDecodeError:
            return {"agent": self.NAME, "response": ai_text, "timestamp": datetime.utcnow().isoformat()}

    def get_notifications(self, limit=50, unread_only=False) -> list[dict]:
        session = Session()
        try:
            q = session.query(Notification).order_by(Notification.created_at.desc())
            if unread_only:
                q = q.filter_by(acknowledged=False)
            return [n.to_dict() for n in q.limit(limit).all()]
        finally:
            session.close()

    def get_unread_count(self) -> int:
        session = Session()
        try:
            return session.query(Notification).filter_by(acknowledged=False).count()
        finally:
            session.close()

    def acknowledge(self, notification_id: int) -> bool:
        session = Session()
        try:
            notif = session.query(Notification).get(notification_id)
            if notif:
                notif.acknowledged = True
                notif.acknowledged_at = datetime.utcnow()
                session.commit()
                return True
            return False
        finally:
            session.close()

    def create_notification(self, shipment_id, ntype, severity, title, message, recipient="dispatcher"):
        session = Session()
        try:
            notif = Notification(
                shipment_id=shipment_id,
                type=ntype,
                severity=severity,
                title=title,
                message=message,
                recipient=recipient,
                created_at=datetime.utcnow(),
            )
            session.add(notif)
            session.commit()
            self.publish("new_notification", notif.to_dict())
            return notif.to_dict()
        finally:
            session.close()

    def _on_status_change(self, data):
        new_status = data.get("new_status")
        ship_id = data.get("shipment_id")
        status_label = (new_status or "").replace("_", " ").title()

        if new_status == "delivered":
            self.create_notification(ship_id, "arrival", "info",
                                     f"Shipment Delivered — {ship_id}",
                                     f"Shipment {ship_id} has been delivered successfully.",
                                     "all")
        elif new_status == "exception":
            self.create_notification(ship_id, "exception", "critical",
                                     f"Exception Alert — {ship_id}",
                                     f"Shipment {ship_id} has encountered an exception requiring immediate attention.",
                                     "all")
        elif new_status == "picked_up":
            self.create_notification(ship_id, "status_change", "info",
                                     f"Cargo Picked Up — {ship_id}",
                                     f"Driver confirmed pickup for shipment {ship_id}.",
                                     "dispatcher")
        elif new_status == "in_transit":
            self.create_notification(ship_id, "status_change", "info",
                                     f"In Transit — {ship_id}",
                                     f"Shipment {ship_id} is now in transit.",
                                     "dispatcher")
        elif new_status == "delayed":
            self.create_notification(ship_id, "delay", "warning",
                                     f"Delay Reported — {ship_id}",
                                     f"Driver reported a delay for shipment {ship_id}.",
                                     "dispatcher")
        elif new_status:
            self.create_notification(ship_id, "status_change", "info",
                                     f"Status Update — {ship_id}",
                                     f"Shipment {ship_id} status changed to {status_label}.",
                                     "dispatcher")

    def _on_delay(self, data):
        ship_id = data.get("shipment_id")
        minutes = data.get("delay_minutes", 0)
        self.create_notification(ship_id, "delay", "warning",
                                 f"Delay Alert — {ship_id}",
                                 f"Shipment {ship_id} is delayed by approximately {minutes} minutes.",
                                 "dispatcher")

    def _on_emergency(self, data):
        ship_id = data.get("shipment_id")
        text = data.get("driver_text", "Emergency reported")
        self.create_notification(ship_id, "exception", "critical",
                                 f"🚨 Emergency — {ship_id}",
                                 f"Driver emergency: {text}. Immediate dispatch response required.",
                                 "all")
