from dataclasses import dataclass
from time import time

from .config import WeixinConnectorConfig
from .session import SessionState, SessionStore

from sdk.python.generic_claw_channel_adapter_sdk.models import MediaRef, NormalizedEvent, RuntimeEvent, SendCommand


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


class MockWeixinConnector:
    """Runnable local connector used to demonstrate the normalized contract."""

    protocol_version = "0.1"

    def __init__(self, config: WeixinConnectorConfig, session_store: SessionStore) -> None:
        self.config = config
        self.session_store = session_store
        self._message_counter = 0
        self._accepted_request_count = 0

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

    def sample_inbound_message(self) -> NormalizedEvent:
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
            text="hello from mock weixin connector",
            media=[MediaRef(kind="image", ref=f"connector://{self.config.connector_id}/media/demo-image")],
            metadata={"raw_type": "text", "is_group": False}
        )

    def accept_send(self, command: SendCommand) -> RuntimeEvent:
        state = self.session_store.load()
        if state.last_error:
            return self._build_runtime_event(
                event_type="degraded",
                state="degraded",
                message=state.last_error,
            )

        self._accepted_request_count += 1

        if self._accepted_request_count >= 2:
            degraded_state = SessionState(is_authenticated=True, last_error="mock connector entered degraded mode")
            self.session_store.save(degraded_state)
            return self._build_runtime_event(
                event_type="degraded",
                state="degraded",
                message=f"accepted request {command.request_id}; connector now degraded",
            )

        ready_state = SessionState(is_authenticated=True, last_error=None)
        self.session_store.save(ready_state)
        return self._build_runtime_event(
            event_type="status",
            state="ready",
            message=f"accepted request {command.request_id}",
        )
