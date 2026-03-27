import json
from pathlib import Path
from typing import Any


class ValidationError(ValueError):
    """Raised when a payload does not satisfy the local schema subset."""


class SchemaValidator:
    """Minimal validator for the local schema subset used by the prototype."""

    def __init__(self, repo_root: Path) -> None:
        self.repo_root = repo_root
        self._schemas: dict[str, dict[str, Any]] = {}

    def validate(self, schema_name: str, payload: dict[str, Any]) -> None:
        schema = self._load_schema(schema_name)
        self._validate_against_schema(payload, schema, path=schema_name)
        self._validate_cross_field_rules(schema_name, payload)

    def _load_schema(self, schema_name: str) -> dict[str, Any]:
        if schema_name not in self._schemas:
            schema_path = self.repo_root / "protocol" / schema_name
            self._schemas[schema_name] = json.loads(schema_path.read_text(encoding="utf-8"))
        return self._schemas[schema_name]

    def _validate_against_schema(self, value: Any, rules: dict[str, Any], path: str) -> None:
        expected_type = rules.get("type")
        if expected_type is not None:
            if isinstance(expected_type, list):
                if not any(self._matches_type(item_type, value) for item_type in expected_type):
                    raise ValidationError(f"{path} does not match any allowed types {expected_type!r}")
            elif not self._matches_type(expected_type, value):
                raise ValidationError(f"{path} must be of type {expected_type!r}")

        if "const" in rules and value != rules["const"]:
            raise ValidationError(f"{path} must equal {rules['const']!r}")
        if "enum" in rules and value not in rules["enum"]:
            raise ValidationError(f"{path} must be one of {rules['enum']!r}")

        if isinstance(value, dict):
            required = rules.get("required", [])
            for field_name in required:
                if field_name not in value:
                    raise ValidationError(f"{path}.{field_name} is required")

            properties = rules.get("properties", {})
            additional_properties = rules.get("additionalProperties", True)

            for field_name, field_value in value.items():
                if field_name in properties:
                    self._validate_against_schema(field_value, properties[field_name], f"{path}.{field_name}")
                elif additional_properties is False:
                    raise ValidationError(f"{path}.{field_name} is not allowed")

        if isinstance(value, list):
            min_items = rules.get("minItems")
            if isinstance(min_items, int) and len(value) < min_items:
                raise ValidationError(f"{path} must contain at least {min_items} items")

            item_rules = rules.get("items")
            if item_rules:
                for index, item in enumerate(value):
                    self._validate_against_schema(item, item_rules, f"{path}[{index}]")

    def _validate_cross_field_rules(self, schema_name: str, payload: dict[str, Any]) -> None:
        if schema_name == "send-command.schema.json":
            text = payload.get("text")
            media = payload.get("media", [])
            if (text is None or text == "") and not media:
                raise ValidationError("send command must contain text or media")

        if schema_name == "channel-envelope.schema.json":
            text = payload.get("text")
            media = payload.get("media", [])
            if (text is None or text == "") and not media:
                raise ValidationError("channel envelope must contain text or media")

        if schema_name == "runtime-status.schema.json":
            event_type = payload.get("type")
            state = payload.get("state")
            allowed_states = {
                "capabilities": {"starting"},
                "login_required": {"login_required"},
                "qr": {"qr_pending"},
                "login_success": {"authorizing"},
                "status": {"starting", "ready", "stopped"},
                "degraded": {"degraded"},
                "error": {"error"},
            }

            if event_type in allowed_states and state not in allowed_states[event_type]:
                raise ValidationError(f"runtime event type {event_type!r} cannot use state {state!r}")

            if event_type == "capabilities" and "capabilities" not in payload:
                raise ValidationError("capabilities event must include capabilities")

            if event_type == "qr" and "expires_at_ms" not in payload:
                raise ValidationError("qr event must include expires_at_ms")

            if event_type != "capabilities" and "capabilities" in payload:
                raise ValidationError("capabilities payload is only valid on capabilities events")

    def _validate_rules(self, field_name: str, value: Any, rules: dict[str, Any]) -> None:
        if "const" in rules and value != rules["const"]:
            raise ValidationError(f"{field_name} must equal {rules['const']!r}")
        if "enum" in rules and value not in rules["enum"]:
            raise ValidationError(f"{field_name} must be one of {rules['enum']!r}")

        expected_type = rules.get("type")
        if expected_type is None:
            return

        if isinstance(expected_type, list):
            if any(self._matches_type(item_type, value) for item_type in expected_type):
                return
            raise ValidationError(f"{field_name} does not match any allowed types {expected_type!r}")

        if not self._matches_type(expected_type, value):
            raise ValidationError(f"{field_name} must be of type {expected_type!r}")

    def _matches_type(self, expected_type: str, value: Any) -> bool:
        if expected_type == "string":
            return isinstance(value, str)
        if expected_type == "integer":
            return isinstance(value, int) and not isinstance(value, bool)
        if expected_type == "array":
            return isinstance(value, list)
        if expected_type == "object":
            return isinstance(value, dict)
        if expected_type == "boolean":
            return isinstance(value, bool)
        if expected_type == "null":
            return value is None
        return True
