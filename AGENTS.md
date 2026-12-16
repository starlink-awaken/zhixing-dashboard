---
type: ssot
owner: governance-team
last_updated: 2026-12-16
last-reviewed: 2026-12-16
lifecycle: entry
status: active
---

# AGENTS.md — Zhixing Dashboard

> 织星·体系全景 —— loopback-only 只读本地驾驶舱（Python http.server + 原生 JS）

## Role

- Layer: L2
- Stack: Python 3 / 原生 JS / bun（e2e 测试）
- Responsibility: 织星·体系全景 —— loopback-only 只读本地驾驶舱（Python http.server + 原生 JS）

## Before Editing

1. Read this file and [`CLAUDE.md`](CLAUDE.md) when it exists.
2. Check `git status --short` inside this project and at the workspace root.
3. Read the specific source or tests you are about to change.
4. Prefer project-local commands and targeted tests.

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
- 新增/修改 SSOT 类文件后同步引用与索引。
- 保持文档 frontmatter 的 `last_updated` 与实际一致。

## Never Do

- 不提交密钥/个人身份/绝对本机路径（用环境变量或 `~`）。
- 不绕过 git hooks（`--no-verify` 等）；钩子失败修根因。
- 不硬编码易变事实（端口、健康数值、计数）到文档。

## Resources

- [README.md](README.md) · [ARCHITECTURE.md](ARCHITECTURE.md) · [CONTRIBUTING.md](CONTRIBUTING.md) · [SECURITY.md](SECURITY.md)
