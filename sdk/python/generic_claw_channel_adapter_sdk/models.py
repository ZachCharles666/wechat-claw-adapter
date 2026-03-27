from dataclasses import dataclass, field
from typing import Any

from .serialization import to_payload


@dataclass(slots=True)
class MediaRef:
    kind: str
    ref: str

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "MediaRef":
        return cls(kind=payload["kind"], ref=payload["ref"])

    def to_payload(self) -> dict[str, Any]:
        return to_payload(self)


@dataclass(slots=True)
class NormalizedEvent:
    protocol_version: str
    channel: str
    connector_id: str
    message_id: str
    chat_id: str
    timestamp_ms: int
    sender_id: str | None = None
    sender_display: str | None = None
    text: str | None = None
    media: list[MediaRef] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "NormalizedEvent":
        return cls(
            protocol_version=payload["protocol_version"],
            channel=payload["channel"],
            connector_id=payload["connector_id"],
            message_id=payload["message_id"],
            chat_id=payload["chat_id"],
            timestamp_ms=payload["timestamp_ms"],
            sender_id=payload.get("sender_id"),
            sender_display=payload.get("sender_display"),
            text=payload.get("text"),
            media=[MediaRef.from_payload(item) for item in payload.get("media", [])],
            metadata=payload.get("metadata", {})
        )

    def to_payload(self) -> dict[str, Any]:
        payload = to_payload(self)
        payload["type"] = "message"
        return payload


@dataclass(slots=True)
class SendCommand:
    protocol_version: str
    request_id: str
    chat_id: str
    text: str | None = None
    media: list[MediaRef] = field(default_factory=list)
    reply_to: str | None = None

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "SendCommand":
        return cls(
            protocol_version=payload["protocol_version"],
            request_id=payload["request_id"],
            chat_id=payload["chat_id"],
            text=payload.get("text"),
            media=[MediaRef.from_payload(item) for item in payload.get("media", [])],
            reply_to=payload.get("reply_to")
        )

    def to_payload(self) -> dict[str, Any]:
        payload = to_payload(self)
        payload["type"] = "send"
        return payload


@dataclass(slots=True)
class RuntimeEvent:
    protocol_version: str
    event_type: str
    connector_id: str
    state: str
    message: str | None = None
    payload: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_payload(cls, payload: dict[str, Any]) -> "RuntimeEvent":
        return cls(
            protocol_version=payload["protocol_version"],
            event_type=payload["type"],
            connector_id=payload["connector_id"],
            state=payload["state"],
            message=payload.get("message"),
            payload={k: v for k, v in payload.items() if k not in {"protocol_version", "type", "connector_id", "state", "message"}}
        )

    def to_payload(self) -> dict[str, Any]:
        payload = {
            "protocol_version": self.protocol_version,
            "type": self.event_type,
            "connector_id": self.connector_id,
            "state": self.state,
            "message": self.message
        }
        payload.update(self.payload)
        return payload
