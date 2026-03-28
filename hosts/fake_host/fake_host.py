from dataclasses import dataclass, field

from sdk.python.generic_claw_channel_adapter_sdk.models import (
    MediaRef,
    NormalizedEvent,
    RuntimeEvent,
    SendAck,
    SendCommand,
    SendError,
)


@dataclass(slots=True)
class FakeHostState:
    current_state: str = "starting"
    messages: list[NormalizedEvent] = field(default_factory=list)
    runtime_events: list[RuntimeEvent] = field(default_factory=list)
    sent_commands: list[SendCommand] = field(default_factory=list)
    send_results: list[SendAck | SendError] = field(default_factory=list)
    outbound_blocked_reason: str | None = None
    last_error: str | None = None
    qr_expires_at_ms: int | None = None
    capabilities: dict[str, bool] = field(default_factory=dict)


class FakeHost:
    """Fake host that enforces ready/degraded semantics for the demo contract."""

    def __init__(self) -> None:
        self.state = FakeHostState()

    def on_message(self, event: NormalizedEvent) -> None:
        self.state.messages.append(event)

    def on_runtime_event(self, event: RuntimeEvent) -> None:
        self.state.runtime_events.append(event)
        self.state.current_state = event.state

        if event.event_type == "capabilities":
            raw_capabilities = event.payload.get("capabilities", {})
            self.state.capabilities = {str(key): bool(value) for key, value in raw_capabilities.items()}

        if event.event_type == "qr":
            expires_at_ms = event.payload.get("expires_at_ms")
            if isinstance(expires_at_ms, int):
                self.state.qr_expires_at_ms = expires_at_ms

        if event.event_type in {"degraded", "error"}:
            self.state.last_error = event.message
            self.stop_outbound(event.payload.get("close_reason") or event.message or event.state)

        if event.event_type == "status" and event.state == "ready":
            self.state.outbound_blocked_reason = None

    def on_send_result(self, result: SendAck | SendError) -> None:
        self.state.send_results.append(result)
        if isinstance(result, SendError) and result.error_code in {
            "connector_degraded",
            "protocol_version_mismatch",
            "timeout",
            "internal_error",
        }:
            self.stop_outbound(result.message or result.error_code)

    def can_send(self) -> bool:
        return self.state.current_state == "ready" and self.state.outbound_blocked_reason is None

    def create_send_command(
        self,
        text: str | None,
        request_id: str = "req_demo",
        media: list[MediaRef] | None = None,
    ) -> SendCommand:
        if not self.can_send():
            raise RuntimeError(
                f"outbound send blocked while state={self.state.current_state!r} "
                f"reason={self.state.outbound_blocked_reason!r}"
            )

        command = SendCommand(
            protocol_version="0.1",
            request_id=request_id,
            chat_id="chat_demo",
            text=text,
            media=list(media or []),
        )
        self.state.sent_commands.append(command)
        return command

    def stop_outbound(self, reason: str) -> None:
        self.state.outbound_blocked_reason = reason
