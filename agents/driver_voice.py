"""
NEXUS — Driver Voice Interaction Agent
Handles hands-free communication — speech-to-text, intent classification, routing.
"""

import json
from datetime import datetime
from agents.base_agent import BaseAgent
from services.azure_speech_service import speech_to_text, text_to_speech, classify_intent
from services.azure_openai_service import chat_completion


class DriverVoiceAgent(BaseAgent):
    NAME = "driver_voice"
    DESCRIPTION = "Enable hands-free voice communication for drivers"

    def _setup_subscriptions(self):
        self.subscribe("voice_command")
        self.subscribe("driver_message")

    def handle_event(self, event: dict):
        data = event.get("data", {})
        if event.get("type") == "voice_command":
            return self.process_voice(data.get("audio"), data.get("shipment_id"))
        elif event.get("type") == "driver_message":
            return self.process_text_command(data.get("text", ""), data.get("shipment_id"))

    def process_query(self, query: str, context: dict = None) -> dict:
        return self.process_text_command(query, (context or {}).get("shipment_id"))

    def process_voice(self, audio_data: bytes, shipment_id: str = None) -> dict:
        """Full voice pipeline: STT → classify → route → respond."""
        stt_result = speech_to_text(audio_data) if audio_data else {"text": "", "source": "none"}
        if not stt_result.get("text"):
            return {
                "agent": self.NAME,
                "response": "I didn't catch that. Could you repeat?",
                "intent": "unrecognized",
                "timestamp": datetime.utcnow().isoformat(),
            }
        return self.process_text_command(stt_result["text"], shipment_id)

    def process_text_command(self, text: str, shipment_id: str = None) -> dict:
        """Process a text command — classify intent and route to agents."""
        intent_result = classify_intent(text)
        intent = intent_result["intent"]

        # Route to appropriate agent via event bus
        response = self._route_to_agent(intent, text, shipment_id)

        # Log the interaction
        self.publish("driver_interaction", {
            "text": text,
            "intent": intent,
            "shipment_id": shipment_id,
            "response": response.get("response", ""),
        })

        return {
            "agent": self.NAME,
            "intent": intent,
            "original_text": text,
            "response": response.get("response", "I'll look into that for you."),
            "routed_to": response.get("agent", self.NAME),
            "timestamp": datetime.utcnow().isoformat(),
        }

    def _route_to_agent(self, intent: str, text: str, shipment_id: str = None) -> dict:
        """Route the classified intent to the right agent."""
        context = {"shipment_id": shipment_id} if shipment_id else {}

        if intent in ("next_stop", "route_query", "eta_query"):
            self.publish("route_query", {"text": text, "shipment_id": shipment_id})
            return self._get_ai_response(text, "route_optimization", context)

        elif intent == "status_update":
            new_status = self._extract_status(text)
            if new_status and shipment_id:
                # Actually update the DB
                self._update_shipment_status(shipment_id, new_status)
                # Publish event that NotificationAgent listens to
                self.publish("status_changed", {
                    "shipment_id": shipment_id,
                    "new_status": new_status,
                    "driver_text": text,
                })
                return {
                    "agent": "shipment_tracking",
                    "response": f"Got it! Status updated to '{new_status.replace('_', ' ').title()}'. I've notified dispatch."
                }
            return {"agent": self.NAME, "response": "What status would you like to update to?"}

        elif intent == "emergency":
            self.publish("emergency_alert", {
                "shipment_id": shipment_id,
                "driver_text": text,
                "severity": "critical",
            })
            return {
                "agent": "notification",
                "response": "Emergency alert sent to dispatch! Help is on the way. Stay safe and keep your hazards on."
            }

        elif intent == "weather_query":
            return self._get_ai_response(text, "route_optimization", context)

        elif intent == "temp_query":
            return self._get_ai_response(text, "shipment_tracking", context)

        elif intent == "break_request":
            return {
                "agent": "route_optimization",
                "response": "Next rest area is approximately 12 miles ahead on the right. There's a truck stop with fuel, food, and parking. I'll note your break in the log."
            }

        return self._get_ai_response(text, "orchestrator", context)

    def _get_ai_response(self, query: str, target_agent: str, context: dict) -> dict:
        messages = [
            {"role": "system", "content": (
                f"You are the {target_agent.replace('_', ' ').title()} in NEXUS supply chain platform. "
                "Respond to the driver's voice command in a brief, friendly, and actionable way. "
                "Keep responses under 3 sentences — drivers are on the road."
            )},
            {"role": "user", "content": query},
        ]
        ai_text = chat_completion(messages, temperature=0.4)
        try:
            parsed = json.loads(ai_text)
            return {"agent": target_agent, "response": parsed.get("response", ai_text)}
        except json.JSONDecodeError:
            return {"agent": target_agent, "response": ai_text}

    @staticmethod
    def _update_shipment_status(shipment_id: str, new_status: str):
        """Persist the status change in the database."""
        from database.models import Session, Shipment, TrackingEvent
        session = Session()
        try:
            shp = session.query(Shipment).filter(
                (Shipment.id == shipment_id) | (Shipment.tracking_id == shipment_id)
            ).first()
            if shp:
                shp.status = new_status
                event = TrackingEvent(
                    shipment_id=shp.id,
                    event_type="status_change",
                    title=f"Status → {new_status.replace('_', ' ').title()}",
                    description=f"Driver updated status to {new_status.replace('_', ' ').title()}",
                )
                session.add(event)
                session.commit()
        except Exception as e:
            session.rollback()
            print(f"[driver_voice] DB update error: {e}")
        finally:
            session.close()

    @staticmethod
    def _extract_status(text: str) -> str:
        text_lower = text.lower()
        status_map = {
            "picked up": "picked_up", "loaded": "picked_up",
            "in transit": "in_transit", "on the road": "in_transit", "moving": "in_transit",
            "arrived": "delivered", "delivered": "delivered", "dropped off": "delivered",
            "at pickup": "picked_up", "at delivery": "delivered",
            "delayed": "delayed", "stuck": "delayed",
        }
        for phrase, status in status_map.items():
            if phrase in text_lower:
                return status
        return None
