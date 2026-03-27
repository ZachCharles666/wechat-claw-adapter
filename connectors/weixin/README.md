# Weixin Reference Connector Skeleton

该目录是 personal / QR-login 风格 Weixin connector 的参考骨架，不包含 `wechat_mp` webhook 模式。

## Goals

- 证明 external connector runtime 可以承载 vendor protocol complexity
- 发出标准 lifecycle events 和 normalized messages
- 暴露最小 session/config/runtime 组件

## Non-goals

- 不实现官方 `wechat_mp` webhook channel
- 不实现真实 vendor protocol reverse engineering
- 不实现生产级守护进程或自动升级

## Files

- `src/config.py`: connector config shape
- `src/session.py`: session/cache abstraction
- `src/runtime.py`: lifecycle and event emission skeleton

## Event Flow

1. connector starts
2. emit `login_required`
3. emit `qr`
4. user scans
5. emit `login_success`
6. emit `status=ready`
7. steady-state receive/send
8. if degraded or error, fail closed for outbound
