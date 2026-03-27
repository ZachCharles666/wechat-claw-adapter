from __future__ import annotations

import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent

from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
from hosts.fake_host import FakeHost
from sdk.python.generic_claw_channel_adapter_sdk import InMemoryDemoLink, SchemaValidator, ValidationError
from sdk.python.generic_claw_channel_adapter_sdk.models import RuntimeEvent


class PrototypeFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = SchemaValidator(REPO_ROOT)
        self.connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
        self.host = FakeHost()
        self.demo = InMemoryDemoLink(connector=self.connector, host=self.host)

    def test_bootstrap_message_and_send_roundtrip(self) -> None:
        for event in self.connector.bootstrap_runtime_events():
            self.validator.validate("runtime-status.schema.json", event.to_payload())
            self.host.on_runtime_event(event)

        self.assertEqual(self.host.state.runtime_events[-1].state, "ready")

        message = self.demo.deliver_message()
        self.validator.validate("channel-envelope.schema.json", message.to_payload())
        self.assertEqual(self.host.state.messages[-1].message_id, message.message_id)

        command = self.host.create_send_command("reply from test", request_id="req_test")
        self.validator.validate("send-command.schema.json", command.to_payload())
        ack = self.demo.send(command)
        self.assertEqual(ack.state, "ready")
        self.assertEqual(ack.message, "accepted request req_test")

        second_command = self.host.create_send_command("reply from test 2", request_id="req_test_2")
        self.validator.validate("send-command.schema.json", second_command.to_payload())
        second_ack = self.demo.send(second_command)
        self.assertEqual(second_ack.state, "degraded")
        self.assertEqual(self.host.state.outbound_blocked_reason, "accepted request req_test_2; connector now degraded")

        with self.assertRaises(RuntimeError):
            self.host.create_send_command("should fail after second send", request_id="req_test_3")

    def test_validator_rejects_missing_required_field(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "send-command.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "send",
                    "request_id": "req_missing_chat"
                }
            )

    def test_validator_rejects_empty_send_command(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "send-command.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "send",
                    "request_id": "req_empty",
                    "chat_id": "chat_demo",
                    "text": "",
                    "media": [],
                    "reply_to": None,
                },
            )

    def test_degraded_runtime_blocks_outbound(self) -> None:
        event = RuntimeEvent(
            protocol_version="0.1",
            event_type="degraded",
            connector_id="weixin-default",
            state="degraded",
            message="connector degraded"
        )
        self.host.on_runtime_event(event)
        self.assertEqual(self.host.state.outbound_blocked_reason, "connector degraded")
        with self.assertRaises(RuntimeError):
            self.host.create_send_command("should fail", request_id="req_after_degraded")


if __name__ == "__main__":
    unittest.main()
