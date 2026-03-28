from __future__ import annotations

import unittest
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
from sdk.python.generic_claw_channel_adapter_sdk import SchemaValidator
from sdk.python.generic_claw_channel_adapter_sdk.models import MediaRef


REPO_ROOT = Path(__file__).resolve().parent.parent
ZEN_CLAW_PATH = REPO_ROOT / "hosts" / "zen-claw" / "external_connector_channel.py"
ZEN_SPEC = spec_from_file_location("zen_claw_external_connector_channel", ZEN_CLAW_PATH)
assert ZEN_SPEC is not None and ZEN_SPEC.loader is not None
ZEN_MODULE = module_from_spec(ZEN_SPEC)
ZEN_SPEC.loader.exec_module(ZEN_MODULE)
ExternalConnectorChannel = ZEN_MODULE.ExternalConnectorChannel


class HostAdapterContractTests(unittest.TestCase):
    def test_zen_claw_adapter_consumes_shared_contract(self) -> None:
        validator = SchemaValidator(REPO_ROOT)
        connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
        channel = ExternalConnectorChannel()

        for event in connector.bootstrap_runtime_events():
            payload = event.to_payload()
            validator.validate("runtime-status.schema.json", payload)
            channel.handle_runtime_event(payload)

        for message in connector.sample_inbound_messages():
            payload = message.to_payload()
            validator.validate("channel-envelope.schema.json", payload)
            channel.handle_normalized_event(payload)

        self.assertTrue(channel.can_send())
        outbound = channel.send_reply(
            text=None,
            request_id="zen_req_1",
            media=[
                MediaRef(
                    kind="file",
                    ref="host://zen-claw/outbound/file",
                    mime_type="text/plain",
                    filename="zen-file.txt",
                    size_bytes=77,
                )
            ],
        )
        validator.validate("send-command.schema.json", outbound.to_payload())

        send_result, runtime_events = connector.accept_send(outbound)
        result_payload = send_result.to_payload()
        validator.validate("send-ack.schema.json", result_payload)
        channel.handle_send_result(result_payload)

        for event in runtime_events:
            channel.handle_runtime_event(event.to_payload())

        self.assertEqual([media.kind for media in channel.state.messages[0].media], ["image"])
        self.assertEqual([media.kind for media in channel.state.messages[1].media], ["file"])
        self.assertEqual(channel.state.send_results[0].request_id, "zen_req_1")


if __name__ == "__main__":
    unittest.main()
