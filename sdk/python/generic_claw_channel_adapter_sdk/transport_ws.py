from __future__ import annotations

import json
from dataclasses import dataclass

from websockets.asyncio.client import connect
from websockets.asyncio.server import Server, ServerConnection, serve
from websockets.exceptions import ConnectionClosedOK

from .models import NormalizedEvent, RuntimeEvent, SendCommand
from .validation import SchemaValidator


@dataclass(slots=True)
class WebSocketServerConfig:
    host: str = "127.0.0.1"
    port: int = 0


class ConnectorWebSocketServer:
    """Minimal WebSocket server that exposes connector events to a host client."""

    def __init__(
        self,
        connector: object,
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
        for event in self.connector.bootstrap_runtime_events():
            await self._send_runtime_event(websocket, event)

        await self._send_message(websocket, self.connector.sample_inbound_message())

        while True:
            try:
                raw_command = json.loads(await websocket.recv())
            except ConnectionClosedOK:
                break

            self.validator.validate("send-command.schema.json", raw_command)
            command = SendCommand.from_payload(raw_command)
            ack = self.connector.accept_send(command)
            await self._send_runtime_event(websocket, ack)

            if ack.event_type in {"degraded", "error"}:
                break

    async def _send_runtime_event(self, websocket: ServerConnection, event: RuntimeEvent) -> None:
        payload = event.to_payload()
        self.validator.validate("runtime-status.schema.json", payload)
        await websocket.send(json.dumps(payload))

    async def _send_message(self, websocket: ServerConnection, event: NormalizedEvent) -> None:
        payload = event.to_payload()
        self.validator.validate("channel-envelope.schema.json", payload)
        await websocket.send(json.dumps(payload))


class WebSocketDemoClient:
    """Minimal host-side WebSocket client for the demo contract."""

    def __init__(self, validator: SchemaValidator) -> None:
        self.validator = validator

    async def run(self, uri: str, host: object) -> dict[str, object]:
        accepted_request_ids: list[str] = []
        rejected_request_ids: list[str] = []
        awaiting_ack = False
        ready_seen = False
        pending_commands = [
            ("reply from websocket demo #1", "req_ws_demo_1"),
            ("reply from websocket demo #2", "req_ws_demo_2"),
            ("reply from websocket demo_3", "req_ws_demo_3"),
        ]

        async with connect(uri) as websocket:
            session_complete = False

            while not session_complete:
                payload = json.loads(await websocket.recv())
                message_type = payload.get("type")

                if message_type == "message":
                    self.validator.validate("channel-envelope.schema.json", payload)
                    event = NormalizedEvent.from_payload(payload)
                    host.on_message(event)
                    if host.can_send() and pending_commands and not awaiting_ack:
                        text, request_id = pending_commands.pop(0)
                        command = host.create_send_command(text, request_id=request_id)
                        command_payload = command.to_payload()
                        self.validator.validate("send-command.schema.json", command_payload)
                        await websocket.send(json.dumps(command_payload))
                        awaiting_ack = True
                    continue

                self.validator.validate("runtime-status.schema.json", payload)
                event = RuntimeEvent.from_payload(payload)
                host.on_runtime_event(event)
                ready_seen = ready_seen or host.can_send()

                if event.message and event.message.startswith("accepted request "):
                    request_id = event.message.split("accepted request ", 1)[1].split(";", 1)[0]
                    accepted_request_ids.append(request_id)

                if event.event_type in {"status", "degraded", "error"}:
                    awaiting_ack = False

                if event.event_type == "status" and host.can_send() and pending_commands and not awaiting_ack:
                    text, request_id = pending_commands.pop(0)
                    command = host.create_send_command(text, request_id=request_id)
                    command_payload = command.to_payload()
                    self.validator.validate("send-command.schema.json", command_payload)
                    await websocket.send(json.dumps(command_payload))
                    awaiting_ack = True

                if ready_seen and not host.can_send() and pending_commands:
                    rejected_request_ids.extend(request_id for _, request_id in pending_commands)
                    pending_commands.clear()

                if not pending_commands and (event.event_type in {"status", "degraded", "error"}):
                    session_complete = True

        return {
            "runtime_states": [event.state for event in host.state.runtime_events],
            "runtime_types": [event.event_type for event in host.state.runtime_events],
            "message_ids": [event.message_id for event in host.state.messages],
            "sent_request_ids": [item.request_id for item in host.state.sent_commands],
            "accepted_request_ids": accepted_request_ids,
            "rejected_request_ids": rejected_request_ids,
            "outbound_blocked_reason": host.state.outbound_blocked_reason,
        }
