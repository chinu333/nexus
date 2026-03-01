"""
NEXUS — Base Agent
All agents inherit from this class. Provides event-bus wiring and shared context.
"""

from datetime import datetime
from services.event_bus import event_bus


class BaseAgent:
    """Abstract base class for all NEXUS agents."""

    NAME = "base_agent"
    DESCRIPTION = "Base agent"

    def __init__(self):
        self.event_bus = event_bus
        self._subscriptions: list[str] = []
        self._setup_subscriptions()

    # ── Override in subclasses ────────────────────────────────────────────────
    def _setup_subscriptions(self):
        """Subscribe to relevant event types."""
        pass

    def handle_event(self, event: dict):
        """Process an incoming event from the bus."""
        pass

    def process_query(self, query: str, context: dict = None) -> dict:
        """Handle a direct query and return structured response."""
        return {
            "agent": self.NAME,
            "response": "Not implemented",
            "timestamp": datetime.utcnow().isoformat(),
        }

    # ── Helpers ───────────────────────────────────────────────────────────────
    def subscribe(self, event_type: str):
        self.event_bus.subscribe(event_type, self.handle_event)
        self._subscriptions.append(event_type)

    def publish(self, event_type: str, data: dict):
        self.event_bus.publish(event_type, data, source=self.NAME)

    def log(self, message: str):
        print(f"[{self.NAME}] {message}")

    def get_info(self) -> dict:
        return {
            "name": self.NAME,
            "description": self.DESCRIPTION,
            "subscriptions": self._subscriptions,
        }
