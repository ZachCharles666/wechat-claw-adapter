from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass
from itertools import count

from websockets.asyncio.client import connect
from websockets.asyncio.server import Server, ServerConnection, serve
from websockets.exceptions import ConnectionClosed, ConnectionClosedOK

from .connector_runtime import ConnectorRuntimeAdapter
from .models import (
    MediaRef,
    NormalizedEvent,
    RuntimeEvent,
    SendAck,
    SendCommand,
    SendError,
    TransportHello,
    TransportHelloAck,
)
from .validation import SchemaValidator


@dataclass(slots=True)
class WebSocketServerConfig:
    host: str = "127.0.0.1"
    port: int = 0
    handshake_timeout_s: float = 1.0
    command_timeout_s: float = 2.0


@dataclass(slots=True)
class WebSocketClientConfig:
    host_id: str = "fake-host"
    session_id: str = "session-demo"
    protocol_version: str = "0.1"


class ConnectorWebSocketServer:
    """WebSocket demo server with an explicit handshake and send-result contract."""

    def __init__(
        self,
        connector: ConnectorRuntimeAdapter,
        validator: SchemaValidator,
        config: WebSocketServerConfig | None = None,
    ) -> None:
        self.connector = connector
        self.validator = validator
        self.config = config or WebSocketServerConfig()
        self._server: Server | None = None
        self.uri: str | None = None

    async def __aenter__(self) -> "ConnectorWebSocketServer":
        self._server = await serve(self._handler, self.config.host, self.config.port)
        socket = self._server.sockets[0]
        bound_port = socket.getsockname()[1]
        self.uri = f"ws://{self.config.host}:{bound_port}"
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()

    async def _handler(self, websocket: ServerConnection) -> None:
        hello_status, hello_payload = await self._recv_json(websocket, timeout_s=self.config.handshake_timeout_s)
        if hello_status == "peer_closed":
            return

        if hello_status == "timeout":
            await self._send_runtime_event(
                websocket,
                RuntimeEvent(
                    protocol_version=self.connector.protocol_version,
                    event_type="error",
                    connector_id=getattr(self.connector, "config", None).connector_id if hasattr(self.connector, "config") else "connector",
                    state="error",
                    message="handshake timeout waiting for hello",
                    payload={"close_reason": "timeout"},
                ),
            )
            await websocket.close()
            return

        connector_id = getattr(self.connector, "config", None).connector_id if hasattr(self.connector, "config") else "connector"
        if hello_payload.get("type") != "hello":
            await self._send_runtime_event(
                websocket,
                RuntimeEvent(
                    protocol_version=self.connector.protocol_version,
                    event_type="error",
                    connector_id=connector_id,
                    state="error",
                    message="invalid handshake payload",
                    payload={"close_reason": "internal_error"},
                ),
            )
            await websocket.close()
            return

        if hello_payload.get("protocol_version") != self.connector.protocol_version:
            await self._send_runtime_event(
                websocket,
                RuntimeEvent(
                    protocol_version=self.connector.protocol_version,
                    event_type="error",
                    connector_id=connector_id,
                    state="error",
                    message="protocol version mismatch",
                    payload={"close_reason": "protocol_version_mismatch"},
                ),
            )
            await websocket.close()
            return

        self.validator.validate("hello.schema.json", hello_payload)
        hello = TransportHello.from_payload(hello_payload)

        hello_ack = TransportHelloAck(
            protocol_version=self.connector.protocol_version,
            connector_id=connector_id,
            session_id=hello.session_id,
            message="handshake accepted",
        )
        await self._send_payload(websocket, "hello-ack.schema.json", hello_ack.to_payload())

        for event in self.connector.bootstrap_runtime_events():
            await self._send_runtime_event(websocket, event)

        for event in self.connector.sample_inbound_messages():
            await self._send_message(websocket, event)

        while True:
            recv_status, raw_command = await self._recv_json(websocket, timeout_s=self.config.command_timeout_s)
            if recv_status == "peer_closed":
                break

            if recv_status == "timeout":
                await self._send_runtime_event(
                    websocket,
                    RuntimeEvent(
                        protocol_version=self.connector.protocol_version,
                        event_type="error",
                        connector_id=connector_id,
                        state="error",
                        message="command timeout waiting for outbound send",
                        payload={"close_reason": "timeout"},
                    ),
                )
                await websocket.close()
                break

            self.validator.validate("send-command.schema.json", raw_command)
            command = SendCommand.from_payload(raw_command)
            send_result, runtime_events = self.connector.accept_send(command)
            if isinstance(send_result, SendAck):
                await self._send_payload(websocket, "send-ack.schema.json", send_result.to_payload())
            else:
                await self._send_payload(websocket, "send-error.schema.json", send_result.to_payload())

            for event in runtime_events:
                await self._send_runtime_event(websocket, event)

            if any(event.event_type in {"degraded", "error"} for event in runtime_events):
                await websocket.close()
                break

    async def _recv_json(
        self,
        websocket: ServerConnection,
        timeout_s: float,
    ) -> tuple[str, dict[str, object] | None]:
        try:
            raw_payload = await asyncio.wait_for(websocket.recv(decode=True), timeout=timeout_s)
        except asyncio.TimeoutError:
            return "timeout", None
        except ConnectionClosedOK:
            return "peer_closed", None
        except ConnectionClosed:
            return "peer_closed", None

        if raw_payload is None:
            return "peer_closed", None

        return "ok", json.loads(raw_payload)

    async def _send_payload(self, websocket: ServerConnection, schema_name: str, payload: dict[str, object]) -> None:
        self.validator.validate(schema_name, payload)
        await websocket.send(json.dumps(payload))

    async def _send_runtime_event(self, websocket: ServerConnection, event: RuntimeEvent) -> None:
        await self._send_payload(websocket, "runtime-status.schema.json", event.to_payload())

    async def _send_message(self, websocket: ServerConnection, event: NormalizedEvent) -> None:
        await self._send_payload(websocket, "channel-envelope.schema.json", event.to_payload())


class WebSocketDemoClient:
    """Host-side WebSocket demo client with explicit hello/send-result handling."""

    _session_counter = count(1)

    def __init__(self, validator: SchemaValidator, config: WebSocketClientConfig | None = None) -> None:
        self.validator = validator
        self.config = config or WebSocketClientConfig()

    async def run(self, uri: str, host: object) -> dict[str, object]:
        accepted_request_ids: list[str] = []
        rejected_request_ids: list[str] = []
        pending_commands = [
            ("reply from websocket demo #1", "req_ws_demo_1", []),
            (
                None,
                "req_ws_demo_2",
                [
                    {
                        "kind": "file",
                        "ref": "host://fake-host/outbound/demo-file",
                        "mime_type": "text/plain",
                        "filename": "host-file.txt",
                        "size_bytes": 64,
                    }
                ],
            ),
            ("reply from websocket demo #3", "req_ws_demo_2", []),
        ]
        session_id = f"{self.config.session_id}-{next(self._session_counter)}"

        async with connect(uri) as websocket:
            hello = TransportHello(
                protocol_version=self.config.protocol_version,
                host_id=self.config.host_id,
                session_id=session_id,
            )
            await self._send_payload(websocket, "hello.schema.json", hello.to_payload())

            session_complete = False
            while not session_complete:
                payload = json.loads(await websocket.recv(decode=True))
                message_type = payload.get("type")

                if message_type == "hello_ack":
                    self.validator.validate("hello-ack.schema.json", payload)
                    TransportHelloAck.from_payload(payload)
                    continue

                if message_type == "message":
                    self.validator.validate("channel-envelope.schema.json", payload)
                    event = NormalizedEvent.from_payload(payload)
                    host.on_message(event)
                    continue

                if message_type == "send_ack":
                    self.validator.validate("send-ack.schema.json", payload)
                    result = SendAck.from_payload(payload)
                    host.on_send_result(result)
                    accepted_request_ids.append(result.request_id)
                elif message_type == "send_error":
                    self.validator.validate("send-error.schema.json", payload)
                    result = SendError.from_payload(payload)
                    host.on_send_result(result)
                    rejected_request_ids.append(result.request_id)
                else:
                    self.validator.validate("runtime-status.schema.json", payload)
                    event = RuntimeEvent.from_payload(payload)
                    host.on_runtime_event(event)
                    if event.event_type == "error":
                        session_complete = True
                    if event.event_type in {"degraded", "error"} and pending_commands:
                        rejected_request_ids.extend(request_id for _, request_id, _ in pending_commands)
                        pending_commands.clear()

                if message_type not in {"send_ack", "send_error"} and host.can_send() and pending_commands:
                    text, request_id, media_payloads = pending_commands.pop(0)
                    command = host.create_send_command(
                        text,
                        request_id=request_id,
                        media=[
                            MediaRef.from_payload(item)
                            for item in media_payloads
                        ] if media_payloads else [],
                    )
                    command_payload = command.to_payload()
                    self.validator.validate("send-command.schema.json", command_payload)
                    await self._send_payload(websocket, "send-command.schema.json", command_payload)

                if not pending_commands and host.state.outbound_blocked_reason is not None:
                    session_complete = True

        return {
            "runtime_states": [event.state for event in host.state.runtime_events],
            "runtime_types": [event.event_type for event in host.state.runtime_events],
            "message_ids": [event.message_id for event in host.state.messages],
            "message_media_kinds": [[media.kind for media in event.media] for event in host.state.messages],
            "sent_request_ids": [item.request_id for item in host.state.sent_commands],
            "accepted_request_ids": accepted_request_ids,
            "rejected_request_ids": rejected_request_ids,
            "send_result_types": [
                "send_ack" if isinstance(item, SendAck) else "send_error"
                for item in host.state.send_results
            ],
            "outbound_blocked_reason": host.state.outbound_blocked_reason,
        }

    async def _send_payload(self, websocket, schema_name: str, payload: dict[str, object]) -> None:
        self.validator.validate(schema_name, payload)
        await websocket.send(json.dumps(payload))
