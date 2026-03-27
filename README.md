# wechat-claw-adapter

A host-agnostic adapter for integrating WeChat-style channel runtimes with claw-based hosts.

## Status

This repository is currently a prototype-first baseline with runnable demos.

What exists today:

- tightened protocol schemas under `protocol/`
- a Python host SDK and local schema validator under `sdk/python/`
- a QR-login style mock Weixin connector under `connectors/weixin/`
- a fake host with fail-closed behavior under `hosts/`
- a local in-memory smoke demo and a real WebSocket demo under `scripts/`
- unit tests covering schema rules, prototype flow, and WebSocket roundtrip under `tests/`

What does not exist yet:

- a production-ready connector runtime
- a production-grade transport/client implementation
- a validated integration with a live host repository

## Quick Start

```powershell
python -m pip install -e .
python -m scripts.demo_minimal_chain
python -m scripts.demo_websocket_chain
python -m unittest discover -s tests -v
```

## Repository Layout

- `protocol/`: protocol schemas for normalized events, send commands, and runtime status
- `sdk/python/`: Python host SDK, local validator, and WebSocket transport helpers
- `connectors/weixin/`: mock Weixin connector for QR-login style runtimes
- `hosts/`: reference host adapters, including a fake host and host-specific skeletons
- `scripts/`: repository helper scripts
- `tests/`: runnable test suite for schema and demo flows

## Design Direction

The project treats a channel connector as:

`standalone runtime + host SDK + transport contract`

The goal is to keep host internals host-specific while standardizing the connector boundary:

- inbound normalized events
- outbound send commands
- runtime lifecycle events
- capability negotiation
- media handoff rules

The adapter core is intended to stay generic across claw-based hosts.
Host-specific integrations should remain thin adapters on top of a shared contract rather than redefine the contract itself.

## Current Scope

The current V1 planning baseline focuses on:

- protocol contract definition
- QR-login lifecycle semantics
- text and image message support
- Python host integration shape
- host portability validation through a second host skeleton
- a runnable local WebSocket prototype

Out of scope for now:

- plugin marketplace support
- remote SaaS control plane
- generalized plugin sandboxing
- any host-specific compatibility layer that would redefine the shared contract

## Current Demos

- `python -m scripts.demo_minimal_chain`
  - in-memory smoke path for the normalized contract
- `python -m scripts.demo_websocket_chain`
  - real local WebSocket demo using `websockets==16.0` with a short multi-command session

## Current Capabilities

- normalized inbound message validation
- outbound send command validation
- runtime lifecycle and capability event validation
- fake host fail-closed behavior for degraded and error states
- local WebSocket roundtrip between mock connector and host
- continued WebSocket session behavior across multiple send attempts with connector-side degrade handling

## Current Limitations

- WebSocket demo is still a local prototype, not a production transport layer
- connector behavior is mock-driven rather than vendor-backed
- no real external claw repository integration is wired yet
- media handling is limited to image references in the demo path

## Next Steps

- validate the generic contract against real claw host integrations
- add host adapters without letting any single host redefine the common protocol
- expand protocol coverage beyond the current text/image demo path
- add stricter schema coverage for additional message and runtime cases

## License

MIT
