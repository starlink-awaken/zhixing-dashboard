# 织星主权全景驾驶舱 AI Agent 服务能力接入指南 (V5.0)

> 本文档规范 AI Agent（包括 Claude Code、Codex、Antigravity、Cursor 及各类自主智能体）如何通过 **标准 MCP (Model Context Protocol)** 协议与 **RESTful API** 接入全景驾驶舱的治理真值图谱、物理证据账本与合规门禁服务。

---

## 一、架构定位与服务边界

```
+-------------------------------------------------------------------------+
|                  AI Agent 生态 (Claude / Codex / AGY)                   |
+------------------------------------+------------------------------------+
                                     |
                       STDIO JSON-RPC 2.0 (MCP)
                                     |
+------------------------------------v------------------------------------+
|       zhixing-observatory-mcp (mcp_server.py · Zero-Dependency)        |
+------------------------------------+------------------------------------+
|  - zhixing_get_panorama            | 全景治理态势与四层控制环           |
|  - zhixing_query_entity            | 5700+ 实体精准元数据查询           |
|  - zhixing_search_observatory      | 全空间实体跨类型检索               |
|  - zhixing_trace_lineage           | 因果上下游依赖拓扑追溯             |
|  - zhixing_get_value_summary       | 950分钟真实时间账本与152 PR指标    |
|  - zhixing_get_compliance_status   | 法定动作与 PASW 物理硬停规则       |
|  - zhixing_read_governed_document  | SHA-256 防篡改权威文档安全分段读取 |
+------------------------------------+------------------------------------+
                                     |
                         只读感知 (100% Read-Only)
                                     v
+-------------------------------------------------------------------------+
|     底层真值内核 (observatory_query.py + current.json + 7大账本日志)    |
+-------------------------------------------------------------------------+
```

### 核心安全准则（严守道法）：
1. **只读感知铁律**：MCP 服务与 REST API 仅提供只读观察，**绝不直接提供工作区文件写入、Git 提交、任务派发等破坏性接口**，100% 防御未授权脏写；
2. **意图提报闭环**：当 Agent 需要提报主权裁决（`sovereign-adjudication/v2`）或场景卡（`scene-card/v2`）草稿时，通过标准通道提交至 OMO Broker 或写入 `.omo/_delivery/outcomes/`，由 Dashboard 异步感知呈现；
3. **上下文预算保护**：所有查询算子均施加紧凑 Token 预算与行数保护（默认 8KB–16KB），防止 Agent 上下文膨胀。

---

## 二、接入方式一：标准 MCP (Model Context Protocol) 挂载

### 1. Claude Code 接入配置
在 `~/.claude.json` 或项目 `.claude/settings.json` 中配置：
```json
{
  "mcpServers": {
    "zhixing-observatory": {
      "command": "/opt/homebrew/bin/python3",
      "args": [
        "/Users/xiamingxing/.local/share/zhixing-dashboard/mcp_server.py"
      ]
    }
  }
}
```

### 2. Antigravity / Cursor / VS Code 接入配置
在 MCP Client 配置文件中添加：
```json
{
  "mcpServers": {
    "zhixing-observatory": {
      "command": "python3",
      "args": [
        "/Users/xiamingxing/.local/share/zhixing-dashboard/mcp_server.py"
      ],
      "env": {
        "PYTHONUNBUFFERED": "1"
      }
    }
  }
}
```

---

## 三、MCP 工具集调用参考 (Tools Reference)

### 1. `zhixing_get_panorama`
- **用途**：智能体会话冷启动时调用，获取当前工作区的宏观治理态势、控制环运转状态、四大主权支柱。
- **调用示例**：
  ```json
  {"name": "zhixing_get_panorama", "arguments": {}}
  ```
- **关键返回**：
  - `entities_known`: 5,790+ 实体
  - `edges_known`: 6,480+ 关系边
  - `live_loops`: 4 个在线控制环状态（如 physical_isolation 为 PASW 强制执行）

### 2. `zhixing_query_entity`
- **用途**：在修改代码或执行 BET 前，查询目标实体的属性与真值证据（支持智能前缀补全）。
- **调用参数**：
  - `entity_id` (string, 必需): 如 `"BET-Y1Q4-T7-03"` 或 `"scene-inbox-to-decision"` 或 `"gate:A1"`
- **调用示例**：
  ```json
  {"name": "zhixing_query_entity", "arguments": {"entity_id": "BET-Y1Q4-T7-03"}}
  ```

### 3. `zhixing_trace_lineage`
- **用途**：改动前必查！追溯指定实体的因果拓扑与上下游依赖，避免修改破坏外部依赖。
- **调用参数**：
  - `entity_id` (string, 必需)
  - `direction` (string, 可选): `"upstream" | "downstream" | "both"` (默认 `"both"`)
  - `depth` (integer, 可选): `1 | 2` (默认 `1`)
- **调用示例**：
  ```json
  {"name": "zhixing_trace_lineage", "arguments": {"entity_id": "BET-Y1Q4-T7-03", "depth": 1}}
  ```

### 4. `zhixing_get_value_summary`
- **用途**：查询当前真实的物理业务收益与证据账本（净节省时间、主权裁决结果、代码交付吞吐）。
- **调用示例**：
  ```json
  {"name": "zhixing_get_value_summary", "arguments": {}}
  ```
- **关键返回**：
  - `total_net_saved_formatted`: `"950.0 分钟"`
  - `adjudications_count`: `5` (采纳率 100%)
  - `total_pr_delivered`: `152 个 PR` (83,769 行代码)
  - `governance_violations_intercepted`: `336 次`

### 5. `zhixing_get_compliance_status`
- **用途**：检查当前智能体会话的合规红线与法定动作。
- **调用示例**：
  ```json
  {"name": "zhixing_get_compliance_status", "arguments": {}}
  ```

### 6. `zhixing_search_observatory`
- **用途**：在全域 5700+ 实体中搜索关联信息。
- **参数**：
  - `q` (string): 关键词
  - `kind` (string, 可选): 过滤类型（如 `bet`, `scene_card`, `spec`, `gate`）
  - `limit` (integer, 可选): 返回条目数上限（1–50）

### 7. `zhixing_read_governed_document`
- **用途**：读取文档库受管权威文档，附带 SHA-256 完整性证明，防止幻觉与篡改。
- **参数**：
  - `document_id` (string, 必需): 如 `"ZX-OBS-VISION-BET-002"`
  - `start_line` (integer, 可选): 起始行号
  - `max_lines` (integer, 可选): 最大行数 (上限 200)

---

## 四、接入方式二：RESTful HTTP API

对于不需要完整 MCP 客户端的自动化脚本、驻留守护进程（Resident Guardian）或 Shell 工具，可通过本机只读 HTTP 接口直连：

- **服务基础地址**：`http://127.0.0.1:43191`

| 端点路径 | 方法 | 说明 | 返回大小 |
|---|---|---|---|
| `/api/v1/agent/quickstart` | GET | **Agent 冷启动极简快照**（红线、台账进度、时间账本） | < 2 KB |
| `/api/v1/agent/panorama` | GET | 全景态势总览（控制环、九大主权面、实体统计） | ~ 5 KB |
| `/api/v1/agent/capabilities` | GET | 可用角色与 BOS 服务能力目录（306 服务, 1257 工具） | ~ 8 KB |
| `/api/v1/agent/next-actions` | GET | 法定合规下一步行动序列与依赖前置检查 | ~ 3 KB |
| `/api/v1/search?q={term}` | GET | 全景知识图谱快速检索 | 分页受控 |
| `/api/v1/entity?id={id}` | GET | 指定实体完整元数据与三轴证据 | ~ 4 KB |
| `/api/v1/lineage?id={id}` | GET | 因果血缘拓扑树 | ~ 12 KB |
| `/api/logs?source=all` | GET | 7 大物理账本高价值事件流与 4 级优先级分层过滤 | 受限分页 |

### 命令行快速体验：
```bash
# 1. 查询极简冷启动上下文
curl -s http://127.0.0.1:43191/api/v1/agent/quickstart | jq .

# 2. 查询 7 大真实账本聚合指标
curl -s http://127.0.0.1:43191/api/logs | jq .value_summary

# 3. 命令行直接执行 MCP 工具
echo '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"zhixing_get_value_summary","arguments":{}}}' | python3 /Users/xiamingxing/.local/share/zhixing-dashboard/mcp_server.py
```
