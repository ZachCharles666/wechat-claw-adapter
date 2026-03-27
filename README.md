# wechat-claw-adapter

面向各类 claw host 的通用 WeChat 风格 channel adapter。

Generic WeChat-style channel adapter for claw-based hosts.

## 中文说明

### 当前状态

当前仓库已经是一个可运行的原型基线，不再只是文档骨架。

目前已有内容：

- `protocol/` 下的协议 schema
- `sdk/python/` 下的 Python host SDK 与本地校验器
- `connectors/weixin/` 下的 QR 登录风格 mock Weixin connector
- `hosts/` 下的 fake host 与 host adapter skeleton
- `scripts/` 下的本地 in-memory demo 与 WebSocket demo
- `tests/` 下覆盖 schema、原型流程和 WebSocket roundtrip 的测试

目前还没有：

- 可直接用于生产环境的 connector runtime
- 生产级 transport/client 实现
- 已完成验证的真实 host 仓库集成

### 快速开始

```powershell
python -m pip install -e .
python -m scripts.demo_minimal_chain
python -m scripts.demo_websocket_chain
python -m unittest discover -s tests -v
```

### 仓库结构

- `protocol/`：normalized event、send command、runtime status 的协议 schema
- `sdk/python/`：Python host SDK、本地校验器、WebSocket transport helper
- `connectors/weixin/`：用于演示的 mock Weixin connector
- `hosts/`：reference host adapter、fake host 与相关 skeleton
- `scripts/`：仓库辅助脚本与 demo 入口
- `tests/`：可直接运行的测试集

### 设计方向

本项目把 channel connector 看作：

`standalone runtime + host SDK + transport contract`

核心目标是把 connector 边界标准化，同时保持各类 claw host 的内部实现自由。当前统一的边界主要包括：

- inbound normalized events
- outbound send commands
- runtime lifecycle events
- capability negotiation
- media handoff rules

这个 adapter core 会持续保持通用，不由任何单一 host 反向定义协议。

### 当前范围

当前 V1 原型主要覆盖：

- protocol contract 定义
- QR 登录 lifecycle 语义
- text / image message 支持
- Python host integration 形态
- 第二 host skeleton 的可移植性验证
- 可运行的本地 WebSocket 原型

当前暂不覆盖：

- plugin marketplace 支持
- remote SaaS control plane
- generalized plugin sandboxing
- 会改写共享 contract 的 host-specific compatibility layer

### 当前 Demo

- `python -m scripts.demo_minimal_chain`
  - 本地 in-memory smoke path
- `python -m scripts.demo_websocket_chain`
  - 基于 `websockets==16.0` 的本地 WebSocket 多轮会话 demo

### 当前能力

- normalized inbound message 校验
- outbound send command 校验
- runtime lifecycle 与 capability event 校验
- fake host 在 degraded / error 状态下的 fail-closed 行为
- mock connector 与 host 间的本地 WebSocket roundtrip
- 多次 send 尝试下的持续会话与 degraded 收口行为

### 当前限制

- WebSocket demo 仍然是本地原型，不是生产 transport
- connector 行为仍然是 mock 驱动，不是厂商 SDK 驱动
- 还没有真实外部 claw 仓库接入
- 当前 demo 的 media 只覆盖 image reference

### 下一步

- 用真实 claw host 集成验证通用 contract
- 在不让单一 host 改写公共协议的前提下补更多 host adapter
- 扩展当前 text / image 之外的协议覆盖范围
- 继续收紧更多消息类型与 runtime case 的 schema

### 许可证

MIT

## English

### Status

This repository is now a runnable prototype baseline rather than a docs-only skeleton.

What exists today:

- protocol schemas under `protocol/`
- a Python host SDK and local validator under `sdk/python/`
- a QR-login style mock Weixin connector under `connectors/weixin/`
- a fake host and host adapter skeletons under `hosts/`
- an in-memory demo and a local WebSocket demo under `scripts/`
- tests covering schema rules, prototype flow, and WebSocket roundtrip under `tests/`

What does not exist yet:

- a production-ready connector runtime
- a production-grade transport/client implementation
- a validated integration with a live host repository

### Quick Start

```powershell
python -m pip install -e .
python -m scripts.demo_minimal_chain
python -m scripts.demo_websocket_chain
python -m unittest discover -s tests -v
```

### Repository Layout

- `protocol/`: schemas for normalized events, send commands, and runtime status
- `sdk/python/`: Python host SDK, local validator, and WebSocket transport helpers
- `connectors/weixin/`: mock Weixin connector for demo purposes
- `hosts/`: reference host adapters, a fake host, and related skeletons
- `scripts/`: helper scripts and demo entrypoints
- `tests/`: runnable test suite

### Design Direction

The project treats a channel connector as:

`standalone runtime + host SDK + transport contract`

The goal is to standardize the connector boundary while keeping host internals flexible across different claw hosts. The shared boundary currently covers:

- inbound normalized events
- outbound send commands
- runtime lifecycle events
- capability negotiation
- media handoff rules

The adapter core is intended to remain generic and must not be redefined by any single host.

### Current Scope

The current V1 prototype focuses on:

- protocol contract definition
- QR-login lifecycle semantics
- text and image message support
- Python host integration shape
- portability validation through a second-host skeleton
- a runnable local WebSocket prototype

Out of scope for now:

- plugin marketplace support
- remote SaaS control plane
- generalized plugin sandboxing
- any host-specific compatibility layer that would redefine the shared contract

### Current Demos

- `python -m scripts.demo_minimal_chain`
  - local in-memory smoke path
- `python -m scripts.demo_websocket_chain`
  - local multi-step WebSocket demo using `websockets==16.0`

### Current Capabilities

- normalized inbound message validation
- outbound send command validation
- runtime lifecycle and capability event validation
- fake-host fail-closed behavior for degraded and error states
- local WebSocket roundtrip between mock connector and host
- continued session behavior across multiple send attempts

### Current Limitations

- the WebSocket demo is still a local prototype, not a production transport layer
- connector behavior is mock-driven rather than vendor-backed
- no real external claw host repository is integrated yet
- media handling in the demo path is limited to image references

### Next Steps

- validate the generic contract against real claw host integrations
- add more host adapters without letting any single host redefine the shared protocol
- expand protocol coverage beyond the current text/image demo path
- tighten schema coverage for more message and runtime cases

### License

MIT
