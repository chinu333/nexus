"""
NEXUS — In-process Event Bus for inter-agent communication.
Lightweight pub/sub supporting async broadcast between agents.
"""

import threading
from collections import defaultdict
from datetime import datetime
from typing import Callable, Any


class EventBus:
    """Thread-safe publish/subscribe event bus."""

    def __init__(self):
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)
        self._lock = threading.Lock()
        self._history: list[dict] = []

    def subscribe(self, event_type: str, handler: Callable):
        with self._lock:
            self._subscribers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: Callable):
        with self._lock:
            if handler in self._subscribers[event_type]:
                self._subscribers[event_type].remove(handler)

    def publish(self, event_type: str, data: Any = None, source: str = "system"):
        event = {
            "type": event_type,
            "data": data,
            "source": source,
            "timestamp": datetime.utcnow().isoformat(),
        }
        with self._lock:
            self._history.append(event)
            if len(self._history) > 5000:
                self._history = self._history[-2500:]
            handlers = list(self._subscribers.get(event_type, []))

        for handler in handlers:
            try:
                handler(event)
            except Exception as exc:
                print(f"[EventBus] Handler error for '{event_type}': {exc}")

    def get_history(self, event_type: str = None, limit: int = 50):
        with self._lock:
            if event_type:
                return [e for e in self._history if e["type"] == event_type][-limit:]
            return self._history[-limit:]


# Singleton instance shared by all agents
event_bus = EventBus()
