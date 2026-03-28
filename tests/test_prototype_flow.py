from __future__ import annotations

import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent

from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
from hosts.fake_host import FakeHost
from sdk.python.generic_claw_channel_adapter_sdk import InMemoryDemoLink, SchemaValidator, ValidationError
from sdk.python.generic_claw_channel_adapter_sdk.models import MediaRef, RuntimeEvent, SendAck


class PrototypeFlowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = SchemaValidator(REPO_ROOT)
        self.connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
        self.host = FakeHost()
        self.demo = InMemoryDemoLink(connector=self.connector, host=self.host)

    def test_bootstrap_messages_and_send_roundtrip(self) -> None:
        for event in self.connector.bootstrap_runtime_events():
            self.validator.validate("runtime-status.schema.json", event.to_payload())
            self.host.on_runtime_event(event)

        self.assertEqual(self.host.state.runtime_events[-1].state, "ready")

        messages = self.demo.deliver_messages()
        self.assertEqual([media.kind for media in messages[0].media], ["image"])
        self.assertEqual([media.kind for media in messages[1].media], ["file"])
        for message in messages:
            self.validator.validate("channel-envelope.schema.json", message.to_payload())

        command = self.host.create_send_command(
            "reply from test",
            request_id="req_test",
            media=[
                MediaRef(
                    kind="file",
                    ref="host://fake-host/outbound/test-file",
                    mime_type="text/plain",
                    filename="test-file.txt",
                    size_bytes=64,
                )
            ],
        )
        self.validator.validate("send-command.schema.json", command.to_payload())
        send_result = self.demo.send(command)
        self.assertIsInstance(send_result, SendAck)
        self.validator.validate("send-ack.schema.json", send_result.to_payload())
        self.assertEqual(send_result.request_id, "req_test")
        self.assertEqual(self.host.state.outbound_blocked_reason, None)

        second_command = self.host.create_send_command("reply from test 2", request_id="req_test_2")
        second_result = self.demo.send(second_command)
        self.assertIsInstance(second_result, SendAck)
        self.assertEqual(self.host.state.runtime_events[-1].state, "degraded")
        self.assertEqual(self.host.state.outbound_blocked_reason, "degraded")

        with self.assertRaises(RuntimeError):
            self.host.create_send_command("should fail after degraded", request_id="req_test_3")

    def test_validator_rejects_missing_required_field(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "send-command.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "send",
                    "request_id": "req_missing_chat",
                },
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
            message="connector degraded",
            payload={"close_reason": "degraded"},
        )
        self.host.on_runtime_event(event)
        self.assertEqual(self.host.state.outbound_blocked_reason, "degraded")
        with self.assertRaises(RuntimeError):
            self.host.create_send_command("should fail", request_id="req_after_degraded")


if __name__ == "__main__":
    unittest.main()
