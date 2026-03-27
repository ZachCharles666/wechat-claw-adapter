"""Python SDK skeleton for generic claw channel adapter."""

from .client import HostAdapterClient
from .handlers import EventHandler
from .in_memory import DemoRunResult, InMemoryDemoLink
from .models import NormalizedEvent, RuntimeEvent, SendCommand
from .transport_ws import ConnectorWebSocketServer, WebSocketDemoClient, WebSocketServerConfig
from .validation import SchemaValidator, ValidationError

__all__ = [
    "ConnectorWebSocketServer",
    "DemoRunResult",
    "EventHandler",
    "HostAdapterClient",
    "InMemoryDemoLink",
    "NormalizedEvent",
    "RuntimeEvent",
    "SchemaValidator",
    "SendCommand",
    "ValidationError",
    "WebSocketDemoClient",
    "WebSocketServerConfig",
]
