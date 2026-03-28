# Protocol Directory

本目录保存 generic claw channel adapter 的协议 schema。

当前阶段已提供可用于本地 demo 和测试的 v0 schema：

- `channel-envelope.schema.json`
- `send-command.schema.json`
- `runtime-status.schema.json`
- `send-ack.schema.json`
- `send-error.schema.json`
- `hello.schema.json`
- `hello-ack.schema.json`

这些 schema 目前由本仓库的本地校验器消费，目标是约束当前原型使用的协议子集，而不是实现完整的 JSON Schema 引擎兼容层。
