from dataclasses import asdict, is_dataclass
from typing import Any


def to_payload(value: Any) -> Any:
    """Convert dataclasses and nested values into JSON-serializable payloads."""
    if is_dataclass(value):
        return {key: to_payload(item) for key, item in asdict(value).items()}
    if isinstance(value, list):
        return [to_payload(item) for item in value]
    if isinstance(value, dict):
        return {key: to_payload(item) for key, item in value.items()}
    return value
