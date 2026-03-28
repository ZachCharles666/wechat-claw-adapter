from __future__ import annotations

import json
from pathlib import Path


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent

    from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
    from hosts.fake_host import FakeHost
    from sdk.python.generic_claw_channel_adapter_sdk import InMemoryDemoLink, SchemaValidator

    validator = SchemaValidator(repo_root)
    connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
    host = FakeHost()
    demo = InMemoryDemoLink(connector=connector, host=host)

    for event in connector.bootstrap_runtime_events():
        validator.validate("runtime-status.schema.json", event.to_payload())
        host.on_runtime_event(event)

    messages = demo.deliver_messages()
    for message in messages:
        validator.validate("channel-envelope.schema.json", message.to_payload())

    command = host.create_send_command("reply from fake host")
    validator.validate("send-command.schema.json", command.to_payload())
    send_result = demo.send(command)
    validator.validate("send-ack.schema.json", send_result.to_payload())

    summary = {
        "runtime_states": [event.state for event in host.state.runtime_events],
        "message_ids": [event.message_id for event in host.state.messages],
        "message_media_kinds": [[media.kind for media in event.media] for event in host.state.messages],
        "sent_request_ids": [item.request_id for item in host.state.sent_commands],
        "send_result_types": [
            "send_ack" if result.to_payload()["type"] == "send_ack" else "send_error"
            for result in host.state.send_results
        ],
        "outbound_blocked_reason": host.state.outbound_blocked_reason,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
