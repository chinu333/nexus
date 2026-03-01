"""
NEXUS — Agent Orchestrator
Central coordinator that routes queries to the appropriate agent and manages collaboration.
"""

import json
from datetime import datetime
from agents.base_agent import BaseAgent
from agents.shipment_tracking import ShipmentTrackingAgent
from agents.driver_voice import DriverVoiceAgent
from agents.route_optimization import RouteOptimizationAgent
from agents.notification import NotificationAgent
from agents.dashboard_agent import DashboardAgent
from services.azure_openai_service import chat_completion


class AgentOrchestrator(BaseAgent):
    NAME = "orchestrator"
    DESCRIPTION = "Route queries to the right agent and coordinate multi-agent workflows"

    def __init__(self):
        super().__init__()
        self.agents = {
            "shipment_tracking": ShipmentTrackingAgent(),
            "driver_voice": DriverVoiceAgent(),
            "route_optimization": RouteOptimizationAgent(),
            "notification": NotificationAgent(),
            "dashboard": DashboardAgent(),
        }
        self.log(f"Initialized with {len(self.agents)} agents")

    def _setup_subscriptions(self):
        self.subscribe("user_query")

    def handle_event(self, event: dict):
        if event.get("type") == "user_query":
            return self.route_query(event["data"].get("query", ""),
                                    event["data"].get("context", {}))

    def process_query(self, query: str, context: dict = None) -> dict:
        return self.route_query(query, context or {})

    def route_query(self, query: str, context: dict = None) -> dict:
        """Classify the query intent and route to the best agent."""
        context = context or {}
        target = self._classify_target(query)

        if target in self.agents:
            result = self.agents[target].process_query(query, context)
        else:
            result = self._general_response(query, context)

        result["orchestrator_routed_to"] = target
        return result

    def get_agent(self, name: str):
        return self.agents.get(name)

    def get_all_agents_info(self) -> list[dict]:
        return [a.get_info() for a in self.agents.values()]

    def _classify_target(self, query: str) -> str:
        q = query.lower()

        # Keyword-based fast classification
        if any(w in q for w in ["track", "where is", "location", "status", "shipment", "eta", "deliver"]):
            return "shipment_tracking"
        if any(w in q for w in ["route", "direction", "navigate", "traffic", "weather", "detour", "next stop"]):
            return "route_optimization"
        if any(w in q for w in ["notify", "alert", "escalat", "notification", "exception"]):
            return "notification"
        if any(w in q for w in ["dashboard", "kpi", "metric", "analytics", "performance", "summary", "overview"]):
            return "dashboard"
        if any(w in q for w in ["voice", "speak", "driver", "hands free"]):
            return "driver_voice"

        return "shipment_tracking"  # default

    def _general_response(self, query: str, context: dict) -> dict:
        kpis = self.agents["dashboard"].get_kpis()
        messages = [
            {"role": "system", "content": (
                "You are NEXUS, a supply chain intelligence orchestrator. "
                "You coordinate five agents: Shipment Tracking, Driver Voice, "
                "Route Optimization, Notification, and Dashboard. "
                f"Current system KPIs: {json.dumps(kpis)}. "
                "Provide helpful, concise answers."
            )},
            {"role": "user", "content": query},
        ]
        ai_text = chat_completion(messages)
        try:
            parsed = json.loads(ai_text)
            return {**parsed, "agent": self.NAME, "timestamp": datetime.utcnow().isoformat()}
        except json.JSONDecodeError:
            return {"agent": self.NAME, "response": ai_text, "timestamp": datetime.utcnow().isoformat()}
