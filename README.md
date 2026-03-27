# wechat-claw-adapter

面向各类 claw host 的通用 WeChat 风格 channel adapter。

Generic WeChat-style channel adapter for claw-based hosts.

## 中文说明

### 项目缘起

我最初关注到，微信接入 clawbot 已经有一条现成命令：

```powershell
npx -y @tencent-weixin/openclaw-weixin-cli@latest install
```

这条命令面向的是 `OpenClaw` 的接入路径，本身很有价值，但也暴露了一个现实问题：
当前 WeChat 风格 channel 与 clawbot 的集成方式，天然更偏向某一个既有 host 的实现形态，而不是一套可以被更多 claw host 直接复用的通用 adapter contract。

于是这个项目的出发点就变得很明确：

- 不是重复做一套只服务单一 host 的专用接入
- 而是把已有接入思路里真正通用的部分抽出来
- 让更多不同类型的 claw host 都能接入 WeChat 风格 channel，并复用同一套边界

### 我做了什么、发现了什么、准备怎么做

在这个过程中，我先把问题拆成了几个层面：

- connector runtime 到底要向 host 暴露什么
- host 真正需要依赖的公共边界是什么
- 哪些能力是通用 contract，哪些只是某个 host 的内部实现

继续往下做之后，逐步确认了几个关键发现：

- 真正需要标准化的不是某个 host 的内部调用方式，而是 connector boundary
- 这条边界至少要覆盖：
  - inbound normalized events
  - outbound send commands
  - runtime lifecycle events
  - capability negotiation
  - media handoff rules
- 如果让某个单一 host 反向定义公共协议，后续其他 claw host 的接入成本会很高
- 因此更合理的方向是：
  - 保持 adapter core 通用
  - 把 host-specific 逻辑压缩成薄适配层
  - 让不同 claw host 复用同一套协议和运行时边界

基于这些判断，这个仓库当前采取的方案是：

- 先定义 protocol schema
- 再提供 Python host SDK 与本地校验器
- 再做一个 mock Weixin connector
- 再通过 fake host 和本地 WebSocket demo 验证这条通用链路是否站得住

### 当前已经做成了什么

到目前为止，这个项目已经不是一个纯规划仓库，而是一个可运行的原型基线：

- 已经有协议 schema，可以约束 normalized event、send command、runtime status
- 已经有 Python SDK 和本地 validator，能消费和校验这套 contract
- 已经有 mock Weixin connector，用来模拟 QR 登录风格的 channel runtime
- 已经有 fake host，用来验证 host 侧如何消费事件、发送命令、在 degraded/error 时 fail-closed
- 已经有本地 in-memory demo 和 WebSocket demo，可以验证这套通用边界在真实会话流程里是否成立
- 已经有测试，覆盖 schema 规则、原型流程和 WebSocket roundtrip

换句话说，这个仓库当前的定位是：

- 不是某一个既有 claw 的专用插件
- 也不是生产环境成品
- 而是一套面向各类 claw host 的通用 WeChat-style adapter prototype
- 用来验证公共 contract、沉淀适配边界，并为后续真实 host 接入打基础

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

### Why This Project Exists

One starting point for this project was the existing WeChat-to-clawbot installation command:

```powershell
npx -y @tencent-weixin/openclaw-weixin-cli@latest install
```

That command is valuable, but it is clearly oriented toward the `OpenClaw` integration path. The broader problem is that WeChat-style channel integration with clawbot should not depend on a single host's internal shape if the goal is to support more claw-based hosts.

This repository exists to extract the reusable part of that integration model and turn it into a generic adapter contract that more claw hosts can adopt.

### What I Did, What I Found, and What I Plan to Do

The work started by separating a few questions:

- what a connector runtime should expose to a host
- what the host actually needs from a shared contract
- which behaviors are generic contract concerns versus host-internal implementation details

That led to several conclusions:

- the thing that needs standardization is the connector boundary, not one host's internal calling convention
- the shared boundary needs to cover:
  - inbound normalized events
  - outbound send commands
  - runtime lifecycle events
  - capability negotiation
  - media handoff rules
- if a single host is allowed to redefine the shared contract, supporting other claw hosts becomes much harder
- the better approach is to keep the adapter core generic and make host-specific integrations thin layers on top

Based on that, the repository currently follows this path:

- define protocol schemas first
- provide a Python host SDK and local validator
- implement a mock Weixin connector
- validate the contract through a fake host and local WebSocket demos

### What It Is Today

At this point, the repository is no longer just a planning workspace. It is a runnable prototype baseline:

- protocol schemas define normalized events, send commands, and runtime status
- the Python SDK and validator can consume and enforce the shared contract
- the mock Weixin connector simulates a QR-login style channel runtime
- the fake host validates event consumption, outbound sending, and fail-closed behavior under degraded or error conditions
- local in-memory and WebSocket demos exercise the shared boundary in a realistic session flow
- tests cover schema rules, prototype flow, and WebSocket roundtrip behavior

In other words, this repository is not a host-specific plugin and not a production-ready deliverable yet. It is a generic WeChat-style adapter prototype intended to validate the shared contract and prepare for real host integrations.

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
