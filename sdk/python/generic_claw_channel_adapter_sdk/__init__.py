"""Python SDK skeleton for generic claw channel adapter."""

from .client import HostAdapterClient
from .connector_runtime import ConnectorRuntimeAdapter
from .handlers import EventHandler
from .in_memory import DemoRunResult, InMemoryDemoLink
from .models import (
    NormalizedEvent,
    RuntimeEvent,
    SendAck,
    SendCommand,
    SendError,
    TransportHello,
    TransportHelloAck,
)
from .transport_ws import ConnectorWebSocketServer, WebSocketDemoClient, WebSocketServerConfig
from .validation import SchemaValidator, ValidationError

__all__ = [
    "ConnectorWebSocketServer",
    "ConnectorRuntimeAdapter",
    "DemoRunResult",
    "EventHandler",
    "HostAdapterClient",
    "InMemoryDemoLink",
    "NormalizedEvent",
    "RuntimeEvent",
    "SendAck",
    "SchemaValidator",
    "SendCommand",
    "SendError",
    "TransportHello",
    "TransportHelloAck",
    "ValidationError",
    "WebSocketDemoClient",
    "WebSocketServerConfig",
]
