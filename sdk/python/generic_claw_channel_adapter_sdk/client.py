from typing import Protocol

from .models import SendCommand, SendResult


class HostAdapterClient(Protocol):
    """Host-facing protocol for sending commands to an external connector."""

    def send(self, command: SendCommand) -> SendResult:
        """Dispatch a normalized outbound command and return an explicit send result."""

    def stop_outbound(self, reason: str) -> None:
        """Fail closed when the connector is degraded or incompatible."""
