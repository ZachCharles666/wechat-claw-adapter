class ExternalConnectorChannel:
    """Minimal host adapter skeleton for a zen-claw style external connector channel."""

    def handle_normalized_event(self, payload: dict) -> None:
        """Map a normalized event into the host's channel abstraction."""
        _ = payload

    def send_reply(self, command: dict) -> None:
        """Map a host reply into a connector send command."""
        _ = command

    def handle_runtime_event(self, payload: dict) -> None:
        """React to ready, degraded, qr, login_required and error events."""
        _ = payload
