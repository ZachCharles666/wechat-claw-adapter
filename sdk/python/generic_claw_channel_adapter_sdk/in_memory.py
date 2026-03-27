from dataclasses import dataclass, field

from .handlers import EventHandler
from .models import NormalizedEvent, RuntimeEvent, SendCommand


@dataclass(slots=True)
class DemoRunResult:
    runtime_events: list[RuntimeEvent] = field(default_factory=list)
    messages: list[NormalizedEvent] = field(default_factory=list)
    sent_commands: list[SendCommand] = field(default_factory=list)


class InMemoryDemoLink:
    """Drive a synchronous demo flow between a connector and a host handler."""

    def __init__(self, connector: object, host: EventHandler) -> None:
        self.connector = connector
        self.host = host
        self.result = DemoRunResult()

    def run_bootstrap(self) -> DemoRunResult:
        for event in self.connector.bootstrap_runtime_events():
            self.host.on_runtime_event(event)
            self.result.runtime_events.append(event)
        return self.result

    def deliver_message(self) -> NormalizedEvent:
        event = self.connector.sample_inbound_message()
        self.host.on_message(event)
        self.result.messages.append(event)
        return event

    def send(self, command: SendCommand) -> RuntimeEvent:
        ack = self.connector.accept_send(command)
        self.result.sent_commands.append(command)
        self.host.on_runtime_event(ack)
        self.result.runtime_events.append(ack)
        return ack
