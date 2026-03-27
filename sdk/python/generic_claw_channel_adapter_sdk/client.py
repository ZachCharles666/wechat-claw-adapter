from typing import Protocol

from .models import SendCommand


class HostAdapterClient(Protocol):
    """Host-facing protocol for sending commands to an external connector."""

    def send(self, command: SendCommand) -> None:
        """Dispatch a normalized outbound command."""

    def stop_outbound(self, reason: str) -> None:
        """Fail closed when the connector is degraded or incompatible."""
