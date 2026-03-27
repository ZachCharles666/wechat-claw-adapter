from __future__ import annotations
import unittest
from pathlib import Path

from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
from hosts.fake_host import FakeHost
from sdk.python.generic_claw_channel_adapter_sdk import (
    ConnectorWebSocketServer,
    SchemaValidator,
    WebSocketDemoClient,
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
        self.assertEqual(summary["sent_request_ids"], ["req_ws_demo_1", "req_ws_demo_2"])
        self.assertEqual(summary["accepted_request_ids"], ["req_ws_demo_1", "req_ws_demo_2"])
        self.assertEqual(summary["rejected_request_ids"], ["req_ws_demo_3"])
        self.assertEqual(summary["outbound_blocked_reason"], "accepted request req_ws_demo_2; connector now degraded")
