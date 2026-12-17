"""让 tests/ 下的用例能导入仓库顶层的扁平模块（live_server/auto_healer 等）。"""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

# 宿主态依赖用例：它们读本机已安装的驾驶舱状态（APP current.json 快照、主仓 bin/ 诊断命令、
# 真实 worktree / registry 计数）。独立检出（CI）没有这些面，按主仓 tests/AGENTS.md 的
# 「宿主态依赖」实践剔除并注明理由 —— 不删用例、不在本机跳过，只在本机状态缺席时 skip。
_HOST_SNAPSHOT = pathlib.Path.home() / ".local/share/zhixing-dashboard/current.json"
_HOST_WORKSPACE_BIN = pathlib.Path.home() / "Workspace/bin/gac"

# 文件名 -> 该文件里依赖宿主状态的用例名
_HOST_BOUND = {
    "test_bos_gateway.py": {
        "test_list_services",
    },
    "test_collector_workspace_root.py": {
        "test_scheduler_command_uses_requested_cwd",
        "test_workflow_command_uses_requested_cwd",
        "test_collect_uses_managed_runtime_and_root",
        "test_collect_reads_inventory_from_same_root",
    },
    "test_evolution_and_radar.py": {
        "test_evolution_diff",
        "test_evolution_timeline",
        "test_health_radar_evaluation",
    },
    "test_mcp_server.py": {
        "test_get_compliance_status",
        "test_get_panorama",
        "test_get_value_summary",
        "test_query_entity_prefixed",
        "test_query_entity_scene_card",
        "test_query_entity_unprefixed_fallback",
        "test_search_observatory",
        "test_trace_lineage",
    },
    "test_new_evolution_endpoints.py": {
        "test_evolution_diff",
        "test_evolution_timeline",
        "test_proposals_lifecycle",
        "test_copilot_presets",
        "test_health_radar",
    },
    "test_observatory_query.py": {
        "test_real_cli_returns_only_json_and_performs_no_network",
    },
    "test_refresh.py": {
        "test_embedded_generation_identical_and_escaped",
        "test_empty_workflow_schema_rejected",
        "test_portfolio_nonterminal_uses_same_sanitized_projection",
        "test_workflow_probe_uses_observe_and_bounded_run_lock_projection",
    },
    "test_source_health_semantics.py": {
        "test_structured_command_diagnostics",
        "test_legacy_probe_accepts_only_command_specific_rc1",
    },
    "test_strategy_sources.py": {
        "test_actual_knowledge_registry_ids_and_counts",
    },
    "test_tokenomics.py": {
        "test_get_stats",
    },
    "test_topology_engine.py": {
        "test_graph",
        "test_interfaces",
        "test_overview",
        "test_projects",
        "test_sentinel",
        "test_workspace_agents",
    },
    "test_workflow.py": {
        "test_collect_success",
    },
}

_HOST_STATE_AVAILABLE = (
    _HOST_SNAPSHOT.exists()
    and _HOST_WORKSPACE_BIN.is_dir()
    and pathlib.Path("/usr/bin/sandbox-exec").is_file()
)


def pytest_collection_modifyitems(config, items):
    if _HOST_STATE_AVAILABLE:
        return
    skip = pytest.mark.skip(reason="宿主态依赖：需要本机驾驶舱快照、主仓 bin/ 诊断面与沙箱运行时")
    for item in items:
        module_name = pathlib.Path(item.module.__file__).name
        bound = _HOST_BOUND.get(module_name)
        if not bound:
            continue
        base_name = item.name.split("[", 1)[0]
        if base_name in bound:
            item.add_marker(skip)
