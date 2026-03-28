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
class ExternalConnectorChannelState:
    current_state: str = "starting"
    messages: list[NormalizedEvent] = field(default_factory=list)
    runtime_events: list[RuntimeEvent] = field(default_factory=list)
    send_results: list[SendAck | SendError] = field(default_factory=list)
    blocked_reason: str | None = None


class ExternalConnectorChannel:
    """Reference host adapter skeleton for consuming the generic connector contract."""

    def __init__(self, channel_id: str = "zen-claw-external") -> None:
        self.channel_id = channel_id
        self.state = ExternalConnectorChannelState()

    def handle_normalized_event(self, payload: dict) -> None:
        event = NormalizedEvent.from_payload(payload)
        self.state.messages.append(event)

    def handle_runtime_event(self, payload: dict) -> None:
        event = RuntimeEvent.from_payload(payload)
        self.state.runtime_events.append(event)
        self.state.current_state = event.state
        if event.event_type in {"degraded", "error"}:
            self.state.blocked_reason = event.payload.get("close_reason") or event.message or event.state
        if event.event_type == "status" and event.state == "ready":
            self.state.blocked_reason = None

    def handle_send_result(self, payload: dict) -> None:
        if payload.get("type") == "send_ack":
            result: SendAck | SendError = SendAck.from_payload(payload)
        else:
            result = SendError.from_payload(payload)
            if result.error_code in {"connector_degraded", "protocol_version_mismatch", "timeout", "internal_error"}:
                self.state.blocked_reason = result.message or result.error_code
        self.state.send_results.append(result)

    def can_send(self) -> bool:
        return self.state.current_state == "ready" and self.state.blocked_reason is None

    def send_reply(
        self,
        command: dict | None = None,
        *,
        text: str | None = None,
        media: list[MediaRef] | None = None,
        request_id: str = "zen_req_demo",
        chat_id: str = "chat_demo",
    ) -> SendCommand:
        if command is not None:
            outbound = SendCommand.from_payload(command)
        else:
            if not self.can_send():
                raise RuntimeError(
                    f"outbound send blocked while state={self.state.current_state!r} "
                    f"reason={self.state.blocked_reason!r}"
                )
            outbound = SendCommand(
                protocol_version="0.1",
                request_id=request_id,
                chat_id=chat_id,
                text=text,
                media=list(media or []),
            )
        return outbound
