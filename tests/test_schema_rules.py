from __future__ import annotations

import unittest
from pathlib import Path

from sdk.python.generic_claw_channel_adapter_sdk import SchemaValidator, ValidationError


REPO_ROOT = Path(__file__).resolve().parent.parent


class SchemaRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.validator = SchemaValidator(REPO_ROOT)

    def test_capabilities_event_requires_capabilities_payload(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "runtime-status.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "capabilities",
                    "connector_id": "weixin-default",
                    "state": "starting",
                    "message": "missing capabilities",
                },
            )

    def test_qr_event_requires_expiry(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "runtime-status.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "qr",
                    "connector_id": "weixin-default",
                    "state": "qr_pending",
                    "message": "missing expiry",
                },
            )

    def test_media_item_must_include_kind_and_ref(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "channel-envelope.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "message",
                    "channel": "weixin",
                    "connector_id": "weixin-default",
                    "message_id": "msg_invalid_media",
                    "chat_id": "chat_demo",
                    "timestamp_ms": 1,
                    "text": None,
                    "media": [{"kind": "image"}],
                    "metadata": {"raw_type": "image", "is_group": False},
                },
            )

    def test_runtime_type_state_pair_must_match(self) -> None:
        with self.assertRaises(ValidationError):
            self.validator.validate(
                "runtime-status.schema.json",
                {
                    "protocol_version": "0.1",
                    "type": "login_success",
                    "connector_id": "weixin-default",
                    "state": "ready",
                    "message": "invalid state for login_success",
                },
            )
