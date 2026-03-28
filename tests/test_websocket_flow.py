from __future__ import annotations

import json
import unittest
from pathlib import Path

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed

from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
from hosts.fake_host import FakeHost
from sdk.python.generic_claw_channel_adapter_sdk import (
    ConnectorWebSocketServer,
    SchemaValidator,
    WebSocketDemoClient,
    WebSocketServerConfig,
)


REPO_ROOT = Path(__file__).resolve().parent.parent


class WebSocketFlowTests(unittest.IsolatedAsyncioTestCase):
    async def test_websocket_roundtrip(self) -> None:
        validator = SchemaValidator(REPO_ROOT)
        connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
        host = FakeHost()

        async with ConnectorWebSocketServer(connector=connector, validator=validator) as server:
            client = WebSocketDemoClient(validator)
            summary = await client.run(server.uri, host)

        self.assertIn("capabilities", summary["runtime_types"])
        self.assertIn("qr", summary["runtime_types"])
        self.assertIn("ready", summary["runtime_states"])
        self.assertIn("degraded", summary["runtime_states"])
        self.assertEqual(summary["message_media_kinds"], [["image"], ["file"]])
        self.assertEqual(summary["sent_request_ids"], ["req_ws_demo_1", "req_ws_demo_2"])
        self.assertEqual(summary["accepted_request_ids"], ["req_ws_demo_1", "req_ws_demo_2"])
        self.assertEqual(summary["rejected_request_ids"], ["req_ws_demo_2"])
        self.assertEqual(summary["send_result_types"], ["send_ack", "send_ack"])
        self.assertEqual(summary["outbound_blocked_reason"], "degraded")

    async def test_version_mismatch_fail_closed(self) -> None:
        validator = SchemaValidator(REPO_ROOT)
        connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())

        async with ConnectorWebSocketServer(connector=connector, validator=validator) as server:
            async with connect(server.uri) as websocket:
                await websocket.send(
                    json.dumps(
                        {
                            "protocol_version": "9.9",
                            "type": "hello",
                            "host_id": "bad-host",
                            "session_id": "bad-session",
                        }
                    )
                )
                payload = json.loads(await websocket.recv())
                validator.validate("runtime-status.schema.json", payload)
                self.assertEqual(payload["type"], "error")
                self.assertEqual(payload["close_reason"], "protocol_version_mismatch")
                with self.assertRaises(ConnectionClosed):
                    await websocket.recv()

    async def test_duplicate_request_id_returns_send_error(self) -> None:
        validator = SchemaValidator(REPO_ROOT)
        connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())

        async with ConnectorWebSocketServer(connector=connector, validator=validator) as server:
            async with connect(server.uri) as websocket:
                await websocket.send(
                    json.dumps(
                        {
                            "protocol_version": "0.1",
                            "type": "hello",
                            "host_id": "fake-host",
                            "session_id": "duplicate-session",
                        }
                    )
                )
                validator.validate("hello-ack.schema.json", json.loads(await websocket.recv()))
                for _ in range(7):
                    await websocket.recv()

                command = {
                    "protocol_version": "0.1",
                    "type": "send",
                    "request_id": "req_duplicate",
                    "chat_id": "chat_demo",
                    "text": "first",
                }
                await websocket.send(json.dumps(command))
                first_result = json.loads(await websocket.recv())
                validator.validate("send-ack.schema.json", first_result)
                ready_follow_up = json.loads(await websocket.recv())
                validator.validate("runtime-status.schema.json", ready_follow_up)
                self.assertEqual(ready_follow_up["type"], "status")

                await websocket.send(json.dumps(command))
                second_result = json.loads(await websocket.recv())
                validator.validate("send-error.schema.json", second_result)
                self.assertEqual(second_result["error_code"], "duplicate_request")

    async def test_handshake_timeout_fail_closed(self) -> None:
        validator = SchemaValidator(REPO_ROOT)
        connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
        config = WebSocketServerConfig(handshake_timeout_s=0.05)

        async with ConnectorWebSocketServer(connector=connector, validator=validator, config=config) as server:
            async with connect(server.uri) as websocket:
                payload = json.loads(await websocket.recv())
                validator.validate("runtime-status.schema.json", payload)
                self.assertEqual(payload["type"], "error")
                self.assertEqual(payload["close_reason"], "timeout")


if __name__ == "__main__":
    unittest.main()
