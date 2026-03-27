from __future__ import annotations

import asyncio
import json
from pathlib import Path

from connectors.weixin.src import MockWeixinConnector, SessionStore, WeixinConnectorConfig
from hosts.fake_host import FakeHost
from sdk.python.generic_claw_channel_adapter_sdk import (
    ConnectorWebSocketServer,
    SchemaValidator,
    WebSocketDemoClient,
)


async def _run() -> dict[str, object]:
    repo_root = Path(__file__).resolve().parent.parent
    validator = SchemaValidator(repo_root)
    connector = MockWeixinConnector(WeixinConnectorConfig(), SessionStore())
    host = FakeHost()

    async with ConnectorWebSocketServer(connector=connector, validator=validator) as server:
        client = WebSocketDemoClient(validator)
        return await client.run(server.uri, host)


def main() -> int:
    summary = asyncio.run(_run())
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
