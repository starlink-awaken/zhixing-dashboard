---
title: README
type: doc
status: active
last-reviewed: 2026-12-16
---

# Zhixing Dashboard

🌐 [简体中文](README.zh.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Contributing](https://img.shields.io/badge/TRs-welcome-brightgreen.svg)](CONTRIBUTING.md)
[![Security](https://img.shields.io/badge/security-policy-blue.svg)](SECURITY.md)
[![Python](https://img.shields.io/badge/python-3-blue.svg)](https://www.python.org/)
[![bun](https://img.shields.io/badge/bun-e2e-ffd698.svg)](https://bun.sh/)

> L3 入口层 · 织星·体系全景 —— loopback-only、只读的本地驾驶舱（Python `http.server` + 原生 JS）。


> 📖 **上手**：[`docs/GUIDE.md`](docs/GUIDE.md) · ▶️ **可运行示例**：[`examples/`](examples/)

## What It Owns

只读全景驾驶舱：单页 dashboard 渲染体系全景、治理台账、观测索引与自愈提案。**不执行命令、不改动运行态、无写 API**。

## Installation

无需第三方依赖（标准库 `http.server`）；端到端测试需要 [bun](https://bun.sh/)。

## Quick Start

```bash
# 启动 dashboard（仅绑定 loopback；端口见 live_server.py 的 DEFAULT_PORT）
python3 live_server.py
# 指定端口
python3 live_server.py --port 8765

# 测试
python3 -m pytest tests/ -q
bun test tests/e2e/
```

> 服务仅监听本机、无认证，**不要**暴露到公网。

## Key Surfaces

- `live_server.py` —— 服务入口（loopback-only，只读）
- `template.html` + `*.js` —— 单页视图（原生 JS）
- `collectors/` —— 数据采集器
- `observatory_query.py` · `topology_engine.py` · `auto_healer.py` · `proposals_store.py` · `strategy_*.py` —— 领域模块
- `proposals/` · `models/` · `schemas/` —— 数据
- `tests/`（含 `e2e/`）

## Documentation

- Developer guide: [`AGENTS.md`](AGENTS.md) · AI context: [`CLAUDE.md`](CLAUDE.md) · [ARCHITECTURE.md](ARCHITECTURE.md)

## SSOT Rules

运行态事实、计数、端口与健康读数不在此维护，以源码与 workspace registry 为准。

## Project Governance

- [Contributing](CONTRIBUTING.md) · [Security Policy](SECURITY.md) · [Changelog](CHANGELOG.md)
- [License](LICENSE) · [Code of Conduct](CODE_OF_CONDUCT.md)

## Getting Help

- [Architecture Overview](ARCHITECTURE.md) · [AGENTS.md](AGENTS.md)

---

## 项目状态 (动态数据)

| 指标 | 权威读源 | 说明 |
|------|----------|------|
| 服务端口 | `live_server.py` → `DEFAULT_PORT` | 以源码为准 |
| 源文件数 | `find . -maxdepth 1 -name "*.py" \| wc -l` | 以实际文件为准 |
| 测试文件数 | `find tests -name "*.py" \| wc -l` | 以实际文件为准 |
