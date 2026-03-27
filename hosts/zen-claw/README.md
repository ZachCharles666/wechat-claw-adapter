# zen-claw Host Adapter Skeleton

该目录描述 `zen-claw` 作为参考 host 如何接入 generic claw channel adapter。

## Mapping

- connector `message` -> host `ExternalConnectorChannel` -> host routing
- host reply -> `SendCommand` -> connector transport
- connector lifecycle event -> host status / operator visibility

## Boundaries

- host 不负责 vendor login/session persistence
- host 不负责 vendor media fetch/upload 细节
- host 不负责 reconnect heuristics

## Non-goals

- 不在当前仓库实现真实 `zen-claw` 代码集成
- 不复制 OpenClaw plugin lifecycle
