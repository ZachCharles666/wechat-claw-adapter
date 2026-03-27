# Contributing

感谢你为 `wechat-claw-adapter` 做贡献。

Thank you for contributing to `wechat-claw-adapter`.

## 中文说明

### 贡献范围

欢迎以下类型的贡献：

- bug 修复
- 协议 schema 收紧与校验器改进
- demo / tests / 文档优化
- 面向各类 claw host 的通用适配能力改进

暂不接受这类改动作为默认方向：

- 让某个单一 host 反向定义公共 contract
- 引入与当前原型无关的大规模重构
- 未经讨论直接加入生产级 vendor-specific 实现

### 开发前建议

提交改动前，请先：

1. 阅读 [README.md](/E:/wechat-claw-adapter/README.md)
2. 确认改动是否仍然保持 generic adapter 边界
3. 运行当前仓库的最小验证命令

### 本地运行

```powershell
python -m pip install -e .
python -m scripts.demo_minimal_chain
python -m scripts.demo_websocket_chain
python -m unittest discover -s tests -v
```

### 提交规范

- 尽量保持改动小而集中
- 优先提交 Pull Request，不直接推送 `main`
- 如果改动影响协议边界、demo 行为或测试预期，请在 PR 描述中说明
- 如果新增 host adapter，也不要让它改写共享协议

建议的 commit message 形式：

```text
feat: short description
fix: short description
test: short description
docs: short description
chore: short description
```

### Pull Request 建议内容

请在 PR 中尽量包含：

- 改动目的
- 关键文件
- 验证命令
- 影响范围
- 是否改变协议或运行时行为

## English

### Contribution Scope

Contributions are welcome for:

- bug fixes
- protocol schema tightening and validator improvements
- demo, test, and documentation improvements
- generic adapter improvements for claw-based hosts

The following are not the default direction for this repository:

- letting any single host redefine the shared contract
- large unrelated refactors
- vendor-specific production integrations without prior discussion

### Before You Start

Before opening a change, please:

1. Read [README.md](/E:/wechat-claw-adapter/README.md)
2. Confirm the change still preserves a generic adapter boundary
3. Run the current verification commands

### Local Commands

```powershell
python -m pip install -e .
python -m scripts.demo_minimal_chain
python -m scripts.demo_websocket_chain
python -m unittest discover -s tests -v
```

### Contribution Guidelines

- Keep changes focused and small when possible
- Prefer pull requests instead of direct pushes to `main`
- Explain any contract, demo, or test behavior changes in the PR body
- New host adapters must not redefine the shared protocol

Recommended commit prefixes:

```text
feat: short description
fix: short description
test: short description
docs: short description
chore: short description
```

### Pull Request Checklist

Try to include:

- purpose of the change
- key files touched
- verification commands run
- scope of impact
- whether protocol or runtime behavior changed
