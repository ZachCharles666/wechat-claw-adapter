# zen-claw Host Adapter Skeleton

该目录描述 `zen-claw` 作为参考 host 如何接入 generic claw channel adapter。

## Mapping

- connector `message` -> host `ExternalConnectorChannel` -> host routing
- host reply -> `SendCommand` -> connector transport
- connector `send_ack` / `send_error` -> host outbound result handling
- connector lifecycle event -> host status / operator visibility

## Boundaries

- host 不负责 vendor login/session persistence
- host 不负责 vendor media fetch/upload 细节
- host 不负责 reconnect heuristics

## Non-goals

- 不在当前仓库实现真实 `zen-claw` 代码集成
- 不复制 OpenClaw plugin lifecycle

## Current Validation Role

当前目录的作用是提供一个真实 host 风格的验证路径，而不是生产集成：

- 验证 host 是否能消费共享 contract
- 验证 host 是否能在 ready 状态发 command
- 验证 host 是否能在 degraded / error 下 fail closed
- 验证该适配层不需要改写共享协议
