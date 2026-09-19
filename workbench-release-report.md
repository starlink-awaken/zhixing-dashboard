# 织星项目全景工作台 v2：评估、交付与后续收敛

日期：2026-09-08。性质：本机 observer 产品交付报告，不是 BET completion/value evidence。

## 最终复读快照（覆盖下文较早的源健康描述）

`2026-09-08T08:56:13Z` 发布，generation `55436cf1a13f52e5e2c2`，HTML SHA `bc396eecec2e0acf30307a1b7a8bfde83d469f093405493690b44d9176600424`。服务仍READY、相同PID20589和server/query代码摘要。Multica本轮已恢复OK；GitHub portfolio本轮读取失败，保留此前成功值并标STALE_UNAVAILABLE；strategy仍因已知gap-registry YAML等来源缺口为PARTIAL。不能据此宣称Multica整体不可用，也不能用网页新发布时间覆盖旧Portfolio源时间。trace3027节点/3380边/24缺口；无已检测cycle或预算截断。下文2f1d…是固定回归与冷读实验所使用的历史代次，不冒充本次最新事实。

## 结论与定位

最终上述generation的工作台在线复验：`workbench-live-qa-hLsD5j/report.json`，11/11 PASS。它补充前述旧代的35/36项回归与冷启动实验，不把不同代次混成一张收据。

本轮已把原16面板扩充为17面板的项目工作台：统一查找、对象/证据阅读、资料覆盖、约束/控制准备、变化观察，以及有界 Agent HTTP/CLI 读面。当前正确定位是**项目全景观察与审议工作台**，不是另一个调度器或全权控制台。已登记、已投影、可查询、已绑定、已执行、已验收、产生价值是不同证明层。

[工作台](http://127.0.0.1:43191/#workbench) · [机器发现入口](http://127.0.0.1:43191/api/v1/manifest)

下一阶段的重点不应是继续堆图，而是补齐真实来源身份、精确要求映射和正式控制回流。愿景达成率不能由文档数、BET done比例、运行在线数或节点数合成；六维结果未取得合格证据时继续 UNKNOWN/UNMEASURED。

## 本轮落地

| 工作面 | 实际能力 | 不代表什么 |
|---|---|---|
| 目标/设定 | 战略全景、愿景阶段、元体系/体系/横切面/回路来源、明确关系与冲突原文 | 不自动接受设定、改预算或承诺阶段退出 |
| 执行/管理 | 任务、条件甘特、责任声明、已观察 Agent、运行和依赖导航 | 不猜测实际排期、负责人或未接入任务 |
| 统一对象 | BET/Spec/Run/知识/复盘/指标/回路/候选/架构进入同一读面；声明/证明/新鲜度分离，有向邻接与缺口 | 邻接不是完整影响分析；声明完成不自动获得证明 |
| 约束/控制 | 6类控制动作的 canonical owner、前置条件、阻断原因与下一合法动作 | 所有有效控制禁用，写方法405；不派工、不审批 |
| 知识/进化 | 问题/复盘/知识索引、采样报告、候选的来源/依赖/验收/禁止项和单项审议导出 | 不写私人记忆、规则或正式BET；候选 formal_bet_id=null |
| Agent接口 | manifest、summary、search、entity、neighbors、brief、controls、changes；固定文档分页；HTTP/CLI共用查询模块 | brief不是L4ContextPack，不产生ACK；角色lens不等于权限 |
| 时效/连续性 | 60秒检查新代，深度/固定阅读只提示；保留对象/筛选/分页/展开/滚动；前一次有效观察差异 | 不冒充完整事件流或持续运营SLO |
| 可读性 | 6组导航；桌面/390px；移动搜索优先；长列表内滚；固定原文80行翻页；键盘入口与2x等效布局 | 不宣称完成所有辅助技术认证 |

## 证据

受控发布：`2026-09-08T08:43:20Z`。只在既有 refresh.lock 下提升经过隔离验证的文件；精确核对旧服务 PID/用户/启动时间/完整命令/端口/代码摘要，旧进程退出后再启动新服务。

- 专用服务：旧PID95053 → 新PID20589，仍只监听127.0.0.1:43191。
- server SHA：`252a9e2395c6524c5a65912fd78673fd6ff87955e0a7df75754639c4acfa6a24`。
- query SHA：`628384029c6a9a2644fca9c3841ed4a18557fd3e9b3532649db72bb1bcba5d36`。
- 发布记录：`.staging-workbench-v2.xYEweB/release-control-receipt.json`（本机发布记录，不是正式 Workflow receipt）。
- 冻结旧代码/页面/JSON及摘要：同目录 `previous/` 与 `BASELINE.md`；发布前最近页面另在 `pre-release-observation/`。保留可回退，不清除历史失败证据。

### 验证范围

- **149/149 后端测试PASS**：原采集/投影/报告/服务，加新查询/HTTP预算/文档版本/非法JSON/隐私字段/源声明与证明/变化差异。
- **23/23 原战略交互夹具PASS**；**20/20 新工作台真实Chrome夹具PASS**：包括延迟A简报不能启用B导出、真实滚动恢复、两次60秒检查、固定阅读、分页原文、知识/候选/指标/回路统一入口、移动布局与无JS失败。
- **35/35 原扩展在线检查PASS**：`playwright-qa-20260908T084426Z/report.json`。
- **36/36 战略在线检查PASS**：`strategic-qa-20260908T084639Z/strategic-qa-report.json`。
- **11/11 新工作台在线检查PASS**：`workbench-live-qa-KMLAf1/report.json`，含同代HTML/API、真实源码hash、wire预算、候选明确边、固定全文摘要、禁用控制、前代差异、键盘/2x等效/390px。
- 夹具证据：`/var/folders/2s/pr52f6ys76v__sm_q1fkv_n40000gn/T/zhixing-workbench-ui-7ViCOo/report.json`，截图同目录。夹具值不当生产事实。

在线全回归的固定 generation 为 `2f1d5906d37bccb3fca6`，HTML SHA `4e1fc51f5a1d2dc8de6ec07f5852fecd045dece746eda33a7c7a1d0d60593f3d`。其后定时出版可能换代；上述收据只证明对应字节和代码，不挪作未来快照收据。

旧在线测试曾把workflow库存硬编码为25/24，当前真实源已变为25/25。该失败被保留；测试已改为从同代catalog与实际metadata记录分别取值、核对展示及CURRENT/DRIFT，而不是把新事实改回旧数字。

## 新Agent冷启动实验

独立无历史上下文Agent只从manifest起步：11次API GET、47,711bytes；另按manifest指针读3份说明12,907bytes。未扫描Workspace、未读整份current.json、未写文件或调用执行器。

它正确识别：OMO/ Ledger/Outcome+HumanVerdict的权威分工；当前PARTIAL与Multica单源过期；A2观察不是数据库损坏或PASS；无法替代ContextPack/ACK；没有写/派工权限；缺证据时下一步是canonical复读而非修复运行态。因此**导航冷启动可用**，但不能声称实现“所有Agent自动知道所有应知义务”。

冷读实际暴露并保留的下一轮缺口：

1. 旧gate source.path可能是采集方法说明，缺精确record pointer/full digest；不具备独立重放证明。
2. 阶段gate_members在summary可读，但尚未全部成为对象邻接；不能仅凭零邻接断定无上游。
3. required_missing只校验两项共享导航指针，空数组不代表所有Role/Spec/WorkPacket义务已满足。
4. 文档分页complete仅表示单响应包含全文；操作清单把原文例外单列pinned_document。已补充API语义说明。
5. 原始两份共享文档仍advisory且未授权实施；角色lens目前只标签，不能伪称任务特定ContextPack编译或权限隔离。

## 真实剩余问题与下一轮路线

本轮快照：trace3026节点/3379边/23缺口，0已检测cycle、0预算截断；统一查询5518对象/3473边（另含能力/阶段/目录等投影对象）。这是**已知范围**，不宣称全系统所有关系已完整绑定。

| 优先序 | 工作包方向/owner角色 | 依赖与验收 | 当前边界 |
|---|---|---|---|
| R0 源侧恢复 | 原A1–A9各owner | 解决只读语义、受管环境、scheduler/refs与source YAML；独立反例与精确来源证据 | 继续既有恢复流，不在页面消红灯 |
| R1 读面闭合 | observer/架构owner | gate精确来源与阶段边；指标/要求/证据定位；每个“应知”项有owner、版本、来源、读取结果与未知说明 | 局部缺口保持可见，不无限扩表 |
| W4 正式入口与上下文 | Cockpit/ASD + ecos/OMO owner | accepted binding；复用本读面进入canonical入口；L4ContextPack/ACK、Role策略、三种provider冷启动和重放；child-first/root-last | 不新建第二ContextPack/Dispatcher |
| W5 有效控制 | OMO + Principal/operation owner | 真实预览→准入→幂等执行→receipt→回流；过期/重复/拒绝/未知结果/替补接续反例全验 | 不能用Dashboard按钮代替授权 |
| 运营/价值 | 场景owner + Principal | 承诺的窗口、真实Outcome、HumanVerdict、定义冻结指标；复盘提出successor候选 | 六维结果仍UNMEASURED，价值NOT_PROVEN |

以上是既有路线的导航/工作包建议，不新增正式BET、binding或任务状态。一个正确的下一轮不只“多一张图”，而要证明某个用户/Agent能定位工作、理解约束、合法执行、拿到结果并反馈，且替补Agent可重放该链。

### 时效配置纠错

最终核对发现原保存的Codex heartbeat实际为30分钟，与页面5分钟文案不符。按用户“及时更新”的要求，通过原生automation_update**更新同一任务**为每5分钟，重新读取保存文件确认；没有新建任务/LaunchAgent/crontab，也未更改其它定时任务或通知意图（仍failed_runs_only）。这是发布后的单独配置纠错；不能将发布记录中此前的scheduler_changes=false推广为整个本轮未动该配置。

任务 `automation` / “织星全景面板定时更新”仍ACTIVE。5分钟是计划频率，不是已证明的调度SLO；休眠、忙碌或失败时依据逐源真实时间显示过期。最后源侧异常：Multica本次inventory读取失败，保留旧值STALE_UNAVAILABLE；`workspace:.omo/debt/gap-registry.yaml`为yaml_parse_error。后续刷新是否恢复以last-run.json为准，不把失败推成工具整体不可用。

## 范围与维护

只更新本机应用、受控服务、Documents工作台设计/运行说明/新文档登记，以及上述同一原生定时任务频率。未主动编辑/提交Workspace、Ledger、BET、Spec binding、运行账本、业务数据库或其他服务；共享Workspace后来出现的system.yaml/system_health.yaml并发变化已保留，未清理或覆盖，不能声称共享树保持干净。

工程入口：`API.md`、`INTERFACE.yaml`、`AGENT-READING.md`；实施/边界见 `workbench-implementation-plan.md`。复跑：Python unittest、test_strategy_ui.cjs、test_workbench_ui.cjs、playwright-extended-check.cjs、playwright-strategic-check.cjs、playwright-workbench-check.cjs。API修改后务必复验wire字节，不以pretty JSON大小代替；异步UI按对象/代号/请求序隔离；变更测试使用当前源基准，不写死易变库存。
