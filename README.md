---
type: ssot
last_updated: 2026-12-16
owner: governance-team
last-reviewed: 2026-12-16
---

# Zhixing Dashboard

织星·体系全景 — 个人智能操作系统的只读全景驾驶舱。

一个 **loopback-only、只读** 的本地 dashboard：渲染体系全景、治理台账、观测索引与自愈提案，
不执行命令、不改动运行态、不提供写 API。

## 特性

- **只读全景页**：`live_server.py` 提供单页驾驶舱（`template.html` + 原生 JS），仅绑定 loopback。
- **采集器**：`collectors/` 从本地 SSOT/台账采集面板数据。
- **观测查询**：`observatory_query.py` 提供 manifest / search / 证据定位。
- **治理与自愈**：`auto_healer.py`、`proposals_store.py` 管理自愈提案与人类裁决。
- **拓扑 / 战略投影**：`topology_engine.py`、`strategy_projection.py`、`health_radar.py`。

## 目录结构

```
zhixing-dashboard/
├── live_server.py          # dashboard 服务入口（loopback-only, 只读）
├── template.html           # 单页模板
├── *.js                    # 前端模块（原生 JS）
├── collectors/             # 数据采集器
├── observatory_query.py    # 观测索引 / 查询
├── auto_healer.py          # 自愈提案执行（需人类批准）
├── proposals_store.py      # 提案存储与裁决
├── topology_engine.py      # 拓扑投影
├── strategy_*.py           # 战略投影
├── health_radar.py         # 健康雷达
├── rag_engine.py           # 检索增强
├── proposals/              # 提案数据
├── models/, schemas/       # 数据模型 / 模式
├── tests/                  # 测试（pytest + tests/e2e/ 端到端）
├── docs/                   # 文档与截图资产（docs/assets/）
└── _archive/               # 历史备份与归档
```

## 运行

```bash
# 默认端口（见 live_server.py 的 DEFAULT_PORT）
python3 live_server.py
# 指定端口
python3 live_server.py --port 8765
```

浏览器打开提示的 loopback 地址即可。服务仅监听本机，无认证，**不要**暴露到公网。

## 测试

```bash
# 单元 / 集成
python3 -m pytest tests/ -q
# 端到端（需要 bun）
bun test tests/e2e/
```

`tests/conftest.py` 会把仓库顶层加入 `sys.path`，使扁平导入（`from live_server import ...`）可用。

## 治理

本项目遵循 omostation 家族治理约定，详见 [CONTRIBUTING.md](CONTRIBUTING.md)（贡献）、
[SECURITY.md](SECURITY.md)（安全）、[CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md)（行为准则）、
[CHANGELOG.md](CHANGELOG.md)（变更记录）、[LICENSE](LICENSE)（MIT）。
