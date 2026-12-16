---
type: ssot
owner: governance-team
last_updated: 2026-12-16
last-reviewed: 2026-12-16
lifecycle: entry
status: active
---

# CLAUDE.md — Zhixing Dashboard

> 织星·体系全景 —— loopback-only 只读本地驾驶舱（Python http.server + 原生 JS）

## Context

- Stack: Python 3 / 原生 JS / bun（e2e 测试）
- Responsibility: 织星·体系全景 —— loopback-only 只读本地驾驶舱（Python http.server + 原生 JS）

## Commands

```bash
python3 live_server.py            # 启动 dashboard（loopback-only）
python3 -m pytest tests/ -q                    # 单元 / 集成
bun test tests/e2e/                            # 端到端
```

## Key Files

```
live_server.py（服务入口）
template.html + *.js（前端）
collectors/
observatory_query.py / topology_engine.py / auto_healer.py
tests/（含 e2e/）
docs/
```

## Always Do

- 改动前读相关源码与测试；跑项目本地测试。
- 保持文档 frontmatter 的 `last_updated` 与实际一致。

## Never Do

- 不提交密钥/个人身份/绝对本机路径。
- 不绕过 git hooks。

## Resources

- [README.md](README.md) · [AGENTS.md](AGENTS.md) · [ARCHITECTURE.md](ARCHITECTURE.md)
