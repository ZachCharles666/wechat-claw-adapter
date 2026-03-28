from dataclasses import dataclass
from time import time

from .config import WeixinConnectorConfig
from .session import SessionState, SessionStore

from sdk.python.generic_claw_channel_adapter_sdk.connector_runtime import ConnectorRuntimeAdapter
from sdk.python.generic_claw_channel_adapter_sdk.models import (
    MediaRef,
    NormalizedEvent,
    RuntimeEvent,
    SendAck,
    SendCommand,
    SendError,
)


@dataclass(slots=True)
class BootstrapRuntimeEvent:
    event_type: str
    message: str | None = None


class WeixinConnectorRuntime:
    """Reference runtime skeleton for QR-login style Weixin connectors."""

    def __init__(self, config: WeixinConnectorConfig, session_store: SessionStore) -> None:
        self.config = config
        self.session_store = session_store

    def bootstrap_events(self) -> list[BootstrapRuntimeEvent]:
        return [
            BootstrapRuntimeEvent(event_type="login_required", message="interactive login required"),
            BootstrapRuntimeEvent(event_type="qr", message="qr issued"),
            BootstrapRuntimeEvent(event_type="login_success", message="login completed"),
            BootstrapRuntimeEvent(event_type="status", message="ready")
        ]


class MockWeixinConnector(ConnectorRuntimeAdapter):
    """Runnable local connector used to demonstrate the normalized contract."""

    protocol_version = "0.1"

    def __init__(self, config: WeixinConnectorConfig, session_store: SessionStore) -> None:
        self.config = config
        self.session_store = session_store
        self._message_counter = 0
        self._accepted_request_count = 0
        self._accepted_request_ids: set[str] = set()

    def _build_runtime_event(
        self,
        event_type: str,
        state: str,
        message: str | None = None,
        **payload: object,
    ) -> RuntimeEvent:
        return RuntimeEvent(
            protocol_version=self.protocol_version,
            event_type=event_type,
            connector_id=self.config.connector_id,
            state=state,
            message=message,
            payload={key: value for key, value in payload.items() if value is not None},
        )

    def bootstrap_runtime_events(self) -> list[RuntimeEvent]:
        self.session_store.save(SessionState(is_authenticated=False, health="starting", last_error=None))
        return [
            self._build_runtime_event(
                event_type="capabilities",
                state="starting",
                message="capabilities advertised",
                capabilities={
                    "interactive_login": self.config.interactive_login,
                    "receive_text": True,
                    "send_text": True,
                    "receive_image": True,
                    "send_image": True,
                    "receive_file": True,
                    "send_file": True,
                },
            ),
            self._build_runtime_event(
                event_type="login_required",
                state="login_required",
                message="interactive login required",
            ),
            self._build_runtime_event(
                event_type="qr",
                state="qr_pending",
                message="scan the QR to continue",
                expires_at_ms=int(time() * 1000) + 60_000,
            ),
            self._build_runtime_event(
                event_type="login_success",
                state="authorizing",
                message="login completed",
            ),
            self._build_runtime_event(
                event_type="status",
                state="ready",
                message="connector ready",
            )
        ]

    def _build_message(self, *, raw_type: str, text: str | None, media: list[MediaRef]) -> NormalizedEvent:
        self._message_counter += 1
        return NormalizedEvent(
            protocol_version=self.protocol_version,
            channel="weixin",
            connector_id=self.config.connector_id,
            message_id=f"msg_{self._message_counter}",
            chat_id="chat_demo",
            timestamp_ms=int(time() * 1000),
            sender_id="user_demo",
            sender_display="Demo Sender",
            text=text,
            media=media,
            metadata={"raw_type": raw_type, "is_group": False}
        )

    def sample_inbound_message(self) -> NormalizedEvent:
        return self.sample_inbound_messages()[0]

    def sample_inbound_messages(self) -> list[NormalizedEvent]:
        return [
            self._build_message(
                raw_type="image",
                text="hello from mock weixin connector",
                media=[
                    MediaRef(
                        kind="image",
                        ref=f"connector://{self.config.connector_id}/media/demo-image",
                        mime_type="image/png",
                        filename="demo-image.png",
                        size_bytes=1024,
                    )
                ],
            ),
            self._build_message(
                raw_type="file",
                text=None,
                media=[
                    MediaRef(
                        kind="file",
                        ref=f"connector://{self.config.connector_id}/media/demo-file",
                        mime_type="text/plain",
                        filename="demo-file.txt",
                        size_bytes=128,
                    )
                ],
            ),
        ]

    def accept_send(self, command: SendCommand) -> tuple[SendAck | SendError, list[RuntimeEvent]]:
        state = self.session_store.load()
        if command.request_id in self._accepted_request_ids:
            return (
                SendError(
                    protocol_version=self.protocol_version,
                    connector_id=self.config.connector_id,
                    request_id=command.request_id,
                    error_code="duplicate_request",
                    message=f"duplicate request_id {command.request_id}",
                ),
                [],
            )

        if state.health in {"degraded", "error"} or state.last_error:
            return (
                SendError(
                    protocol_version=self.protocol_version,
                    connector_id=self.config.connector_id,
                    request_id=command.request_id,
                    error_code="connector_degraded",
                    message=state.last_error or "connector not ready for outbound send",
                ),
                [],
            )

        self._accepted_request_ids.add(command.request_id)
        self._accepted_request_count += 1
        ack = SendAck(
            protocol_version=self.protocol_version,
            connector_id=self.config.connector_id,
            request_id=command.request_id,
            message=f"accepted request {command.request_id}",
        )

        if self._accepted_request_count >= 2:
            degraded_state = SessionState(
                is_authenticated=True,
                health="degraded",
                last_error="mock connector entered degraded mode",
            )
            self.session_store.save(degraded_state)
            degraded_event = self._build_runtime_event(
                event_type="degraded",
                state="degraded",
                message="connector now degraded after repeated outbound send",
                close_reason="degraded",
            )
            return ack, [degraded_event]

        ready_state = SessionState(is_authenticated=True, health="ready", last_error=None)
        self.session_store.save(ready_state)
        ready_event = self._build_runtime_event(
            event_type="status",
            state="ready",
            message="connector ready for additional outbound send",
        )
        return ack, [ready_event]
