from typing import Protocol

from .models import NormalizedEvent, RuntimeEvent, SendResult


class EventHandler(Protocol):
    """Host-facing callback contract for normalized connector events."""

    def on_message(self, event: NormalizedEvent) -> None:
        """Consume a normalized inbound message."""

    def on_runtime_event(self, event: RuntimeEvent) -> None:
        """Consume runtime lifecycle events such as ready, degraded, or qr."""

    def on_send_result(self, result: SendResult) -> None:
        """Consume an explicit outbound send result."""
