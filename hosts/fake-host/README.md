# Fake Host Validation Skeleton

该目录用于第二 host 验证，默认替代真实 OpenClaw 环境。

## Validation Matrix

- 能接收 normalized inbound message
- 能发送 normalized outbound command
- 能消费 runtime lifecycle events
- 能在 handshake mismatch 或 degraded 时停止 outbound

## Future Replacement

若后续拿到真实 OpenClaw 环境：

- 保留协议边界不变
- 用真实 host adapter 替换本目录的 stub
- 不把 OpenClaw plugin SDK 反向提升为通用协议标准
