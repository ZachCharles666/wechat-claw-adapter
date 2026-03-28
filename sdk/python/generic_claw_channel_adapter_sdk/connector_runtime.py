from typing import Protocol

from .models import NormalizedEvent, RuntimeEvent, SendCommand, SendResult


class ConnectorRuntimeAdapter(Protocol):
    """Connector-owned runtime boundary consumed by transports and host adapters."""

    protocol_version: str

    def bootstrap_runtime_events(self) -> list[RuntimeEvent]:
        """Return lifecycle events emitted when a host session starts."""

    def sample_inbound_messages(self) -> list[NormalizedEvent]:
        """Return a small set of inbound messages for demo and validation flows."""

    def accept_send(self, command: SendCommand) -> tuple[SendResult, list[RuntimeEvent]]:
        """Process an outbound command and emit a send result plus follow-up runtime events."""
