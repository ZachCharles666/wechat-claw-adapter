# Python Host SDK Skeleton

本目录提供 Python host 集成 generic claw channel adapter 的可运行原型接口。

## Goals

- 定义 host 如何消费 normalized event
- 定义 host 如何发送 send command
- 定义显式 `send_ack` / `send_error`
- 定义显式 `hello` / `hello_ack` transport handshake
- 提供本地 schema 校验和 WebSocket demo transport

## Non-goals

- 不实现进程拉起和监督
- 不依赖 `zen-claw` 私有接口
- 不把某一个 claw host 的私有接口升级为公共标准

## Package Layout

- `models.py`: protocol-facing dataclasses
- `connector_runtime.py`: connector-owned runtime adapter boundary
- `client.py`: host-facing client protocol
- `handlers.py`: event handler interface
- `validation.py`: local schema validator for the repository schema subset
- `transport_ws.py`: local WebSocket demo transport

## Expected Usage

1. host 消费 runtime event 和 normalized message
2. host 消费显式 `SendAck` / `SendError`
3. host 在 ready 状态下生成 `SendCommand`
4. transport 通过 `hello` / `hello_ack` 建立本地 WebSocket 会话
5. host 在 degraded/error 下 fail closed

## Import Path

当前推荐的仓库内导入路径是：

```python
from sdk.python.generic_claw_channel_adapter_sdk import SchemaValidator
```
