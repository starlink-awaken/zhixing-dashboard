---
type: ssot
owner: governance-team
last_updated: 2026-12-16
last-reviewed: 2026-12-16
lifecycle: entry
status: active
---

# Zhixing Dashboard — Architecture

> **Layer**: L3 入口层
> **Role**: 织星·体系全景 —— loopback-only、只读的本地驾驶舱
> **Stack**: Python 3（`http.server`）+ 原生 JS + bun（端到端测试）

## 分层

```
live_server.py        入口：单页服务（仅绑定 loopback，--port）
template.html + *.js  视图层：原生 JS 渲染
collectors/           采集层：从本地 SSOT / 台账采集面板数据
领域模块                observat
│                      ├─ observatory_query.py   观测索引 / 查询
│                      ├─ topology_engine.py     拓扑投影
│                      ├─ auto_healer.py         自愈提案执行（需人类批准）
│                      ├─ proposals_store.py     提案存储与裁决
│                      └─ strategy_*.py          战略投影
数据                    proposals/ · models/ · schemas/
tests/                 单元 / 集成（pytest）+ tests/e2e/（bun）
```

## 关键约束

- **只读**：不执行命令、不改动运行态、无写 API。
- **loopback-only**：服务仅监听本机，无认证，不要暴露到公网。
- 来源注入是测试 seam，可执行文件无路径/来源参数。

## 目录结构

```
zhixing-dashboard/
├── live_server.py · template.html · *.js
├── collectors/
├── proposals/ · models/ · schemas/
├── tests/（含 e2e/）
├── docs/（文档与 docs/assets/）
└── _archive/
```
