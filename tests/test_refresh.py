import hashlib, importlib.util, json, subprocess, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
SPEC=importlib.util.spec_from_file_location("refresh", Path(__file__).resolve().parents[1] / "refresh.py")
M=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(M)
_SEED_AVAILABLE = M.SEED.exists()
SEED=json.loads(M.SEED.read_text())["data"] if _SEED_AVAILABLE else None
T="2026-09-08T02:00:00Z"
@unittest.skipUnless(_SEED_AVAILABLE, f"需要本地数据快照: {M.SEED}")
class RefreshTests(unittest.TestCase):
    def test_environment_evidence_probe_updates_gate_without_claiming_full_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); allowed = root / 'agents'; allowed.mkdir()
            evidence = allowed / 'attempt-01'; evidence.mkdir()
            summary = {
                'schema': 'execution-environment-evidence/v1', 'gate_id': 'A1',
                'result': 'PARTIAL', 'qualification_state': 'A1_R0_BRANCH_ADMISSION_VERIFIED',
                'full_gate_state': 'NOT_PROVEN', 'value_indicator_policy': False,
                'external_side_effects': 'disabled', 'workspace_writes': 0,
                'clone': {'root_sha': 'a' * 40, 'manifest_digest': 'b' * 64,
                          'branch': 'agent/a--b', 'actor_id': 'a', 'delivery_attempt_id': 'b',
                          'root_clean': True, 'top_level_submodules_verified': 16},
                'checks': [{'id': 'check-1', 'returncode': 0, 'assertion': 'pass',
                            'stdout_sha256': 'c' * 64, 'stderr_sha256': 'd' * 64,
                            'stdout_bytes': 1, 'stderr_bytes': 0}],
                'default_gate': {'unbound_start_result': 'REJECTED', 'reason': 'missing_bet_id',
                                 'run_created': False, 'live_locks': 0, 'stale_locks': 0},
                'proven': ['managed-clone-branch-contract'],
                'missing': ['formal-A1-combined-release-receipt'], 'observed_at': T,
            }
            path = evidence / 'summary.json'; path.write_text(json.dumps(summary))
            app = root / 'app'; app.mkdir()
            (app / 'execution-environment-sources.json').write_text(json.dumps({
                'schema': 'execution-environment-source-registry/v1', 'sources': [{
                    'id': 'a1-r0-01', 'gate_id': 'A1', 'summary_path': str(path),
                    'expected_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'stale_after_seconds': 86400}]}))
            with patch.object(M, 'APP', app), patch.object(M, 'ENVIRONMENT_EVIDENCE_ALLOWED_ROOT', allowed), patch.object(M, 'now', return_value=T):
                observation = M.probe_environment_evidence()
                data = M.apply_results(SEED, [('environment_evidence', observation, None)], T)
            record = observation['records'][0]
            self.assertEqual(record['qualification_state'], 'A1_R0_BRANCH_ADMISSION_VERIFIED')
            self.assertEqual(record['full_gate_state'], 'NOT_PROVEN')
            self.assertEqual(record['freshness']['state'], 'FRESH')
            gate = next(item for item in data['runtime']['gates'] if item['id'] == 'A1')
            self.assertTrue(gate['verdict'].startswith('PARTIAL'))
            self.assertNotIn('PASS', gate['verdict'])
            self.assertIn('formal-A1-combined-release-receipt', gate['next'])
            self.assertNotIn(str(path), json.dumps(observation))

    def test_environment_evidence_probe_rejects_full_pass_with_missing_items(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); allowed = root / 'allowed'; allowed.mkdir()
            path = allowed / 'summary.json'
            path.write_text(json.dumps({
                'schema': 'execution-environment-evidence/v1', 'gate_id': 'A1', 'result': 'PASS',
                'qualification_state': 'A1_PASS', 'full_gate_state': 'PASS',
                'value_indicator_policy': False, 'external_side_effects': 'disabled',
                'workspace_writes': 0, 'clone': {'root_sha': 'a' * 40, 'manifest_digest': 'b' * 64,
                    'branch': 'agent/a--b', 'actor_id': 'a', 'delivery_attempt_id': 'b',
                    'root_clean': True, 'top_level_submodules_verified': 16},
                'checks': [], 'default_gate': {}, 'proven': ['x'], 'missing': ['still-missing'],
                'observed_at': T}))
            app = root / 'app'; app.mkdir()
            (app / 'execution-environment-sources.json').write_text(json.dumps({
                'schema': 'execution-environment-source-registry/v1', 'sources': [{
                    'id': 'bad-pass', 'gate_id': 'A1', 'summary_path': str(path),
                    'expected_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'stale_after_seconds': 86400}]}))
            with patch.object(M, 'APP', app), patch.object(M, 'ENVIRONMENT_EVIDENCE_ALLOWED_ROOT', allowed), patch.object(M, 'now', return_value=T):
                with self.assertRaises(ValueError):
                    M.probe_environment_evidence()

    def test_reference_cell_probe_accepts_only_digest_bound_attempt_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            allowed = root / 'agents' / 'reference-cell'
            evidence = allowed / 'attempts' / 'probe-01' / 'evidence' / 'direct-local-r0'
            evidence.mkdir(parents=True)
            summary = {
                'schema': 'direct-local-reference-cell-r0-canary/v1',
                'result': 'PASS', 'scope': 'attempt-local canary; not completion',
                'ledger_bound': False, 'value_indicator_policy': False,
                'external_side_effects': 'disabled', 'workspace_writes': 0,
                'clone_root_sha': 'a' * 40,
                'cell': {'cell_id': 'cell-1', 'state': 'completed', 'handoff_count': 2,
                         'roles': ['planner', 'executor', 'verifier']},
                'execution': {'backend': 'local', 'risk': 'R0', 'completed': True,
                              'action': 'read_file', 'source': 'ARCHITECTURE.md',
                              'result_digest': 'sha256:' + 'b' * 64},
                'verification': {'verdict': 'accept', 'score': 0.93, 'schema': 'verdict/v1'},
                'mesh': {'workflow_run_id': 'run-1', 'final_state': 'verified',
                         'event_types': ['WorkflowRequested', 'WorkflowAdmitted', 'StepDispatched',
                                         'WorkerAcknowledged', 'StepStarted', 'ToolInvocationRecorded',
                                         'WorkflowSucceeded', 'EvidenceRecorded', 'WorkflowVerified'],
                         'event_count': 9,
                         'receipt_event_id': 'receipt-1', 'receipt_schema': 'sandbox-tool-receipt/v1',
                         'replay_status': 'replayed', 'replay_event_count_delta': 0},
                'observed_at': T,
            }
            summary_path = evidence / 'summary.json'
            summary_path.write_text(json.dumps(summary))
            summary_sha = hashlib.sha256(summary_path.read_bytes()).hexdigest()
            app = root / 'app'; app.mkdir()
            (app / 'reference-cell-sources.json').write_text(json.dumps({
                'schema': 'reference-cell-source-registry/v1',
                'sources': [{'id': 'direct-local-r0-probe-01', 'summary_path': str(summary_path),
                             'expected_sha256': summary_sha, 'stale_after_seconds': 3600}],
            }))
            with patch.object(M, 'APP', app), patch.object(M, 'REFERENCE_CELL_ALLOWED_ROOT', allowed), patch.object(M, 'now', return_value=T):
                result = M.probe_reference_cell()
                self.assertEqual(result['state'], 'OBSERVED')
                self.assertEqual(result['latest']['result'], 'PASS')
                self.assertFalse(result['latest']['ledger_bound'])
                self.assertEqual(result['latest']['mesh']['final_state'], 'verified')
                self.assertEqual(result['latest']['qualification_state'], 'R0_CANARY_VERIFIED')
                self.assertEqual(result['latest']['freshness']['state'], 'FRESH')
                self.assertNotIn(str(summary_path), json.dumps(result))
                summary['workspace_writes'] = 1
                summary_path.write_text(json.dumps(summary))
                changed_sha = hashlib.sha256(summary_path.read_bytes()).hexdigest()
                registry = json.loads((app / 'reference-cell-sources.json').read_text())
                registry['sources'][0]['expected_sha256'] = changed_sha
                (app / 'reference-cell-sources.json').write_text(json.dumps(registry))
                with self.assertRaises(ValueError):
                    M.probe_reference_cell()
                summary['workspace_writes'] = 0
                summary['mesh']['event_types'] = list(reversed(summary['mesh']['event_types']))
                summary_path.write_text(json.dumps(summary))
                registry['sources'][0]['expected_sha256'] = hashlib.sha256(summary_path.read_bytes()).hexdigest()
                (app / 'reference-cell-sources.json').write_text(json.dumps(registry))
                with self.assertRaises(ValueError):
                    M.probe_reference_cell()

    def test_reference_cell_probe_keeps_verified_history_but_marks_stale_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); allowed = root / 'allowed'; allowed.mkdir()
            summary = {
                'schema': 'direct-local-reference-cell-r0-canary/v1', 'result': 'PASS',
                'scope': 'attempt-local canary; not completion', 'ledger_bound': False,
                'value_indicator_policy': False, 'external_side_effects': 'disabled',
                'workspace_writes': 0, 'clone_root_sha': 'a' * 40,
                'cell': {'cell_id': 'cell-1', 'state': 'completed', 'handoff_count': 2,
                         'roles': ['planner', 'executor', 'verifier']},
                'execution': {'backend': 'local', 'risk': 'R0', 'completed': True,
                              'action': 'read_file', 'source': 'ARCHITECTURE.md',
                              'result_digest': 'sha256:' + 'b' * 64},
                'verification': {'verdict': 'accept', 'score': 0.93, 'schema': 'verdict/v1'},
                'mesh': {'workflow_run_id': 'run-1', 'final_state': 'verified',
                         'event_types': ['WorkflowRequested', 'WorkflowAdmitted', 'StepDispatched',
                                         'WorkerAcknowledged', 'StepStarted', 'ToolInvocationRecorded',
                                         'WorkflowSucceeded', 'EvidenceRecorded', 'WorkflowVerified'],
                         'event_count': 9, 'receipt_event_id': 'receipt-1',
                         'receipt_schema': 'sandbox-tool-receipt/v1', 'replay_status': 'replayed',
                         'replay_event_count_delta': 0},
                'observed_at': '2026-09-08T00:00:00Z',
            }
            path = allowed / 'summary.json'; path.write_text(json.dumps(summary))
            app = root / 'app'; app.mkdir()
            (app / 'reference-cell-sources.json').write_text(json.dumps({
                'schema': 'reference-cell-source-registry/v1', 'sources': [{
                    'id': 'old-canary', 'summary_path': str(path),
                    'expected_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                    'stale_after_seconds': 3600}]}))
            with patch.object(M, 'APP', app), patch.object(M, 'REFERENCE_CELL_ALLOWED_ROOT', allowed), patch.object(M, 'now', return_value=T):
                result = M.probe_reference_cell()
            self.assertEqual(result['latest']['qualification_state'], 'R0_CANARY_VERIFIED')
            self.assertEqual(result['latest']['freshness']['state'], 'STALE')
            self.assertGreater(result['latest']['freshness']['age_seconds'], 3600)

    def test_reference_cell_probe_rejects_path_escape_and_digest_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); allowed = root / 'allowed'; allowed.mkdir()
            outside = root / 'outside.json'; outside.write_text('{}')
            app = root / 'app'; app.mkdir()
            registry = {'schema': 'reference-cell-source-registry/v1', 'sources': [{
                'id': 'escape', 'summary_path': str(outside),
                'expected_sha256': hashlib.sha256(outside.read_bytes()).hexdigest(),
                'stale_after_seconds': 3600}]}
            (app / 'reference-cell-sources.json').write_text(json.dumps(registry))
            with patch.object(M, 'APP', app), patch.object(M, 'REFERENCE_CELL_ALLOWED_ROOT', allowed):
                with self.assertRaises(ValueError):
                    M.probe_reference_cell()
            inside = allowed / 'summary.json'; inside.write_text('{}')
            registry['sources'][0].update(summary_path=str(inside), expected_sha256='0' * 64)
            (app / 'reference-cell-sources.json').write_text(json.dumps(registry))
            with patch.object(M, 'APP', app), patch.object(M, 'REFERENCE_CELL_ALLOWED_ROOT', allowed):
                with self.assertRaises(ValueError):
                    M.probe_reference_cell()

    def test_previous_snapshot_cache_is_generated_only_and_invalid_input_preserves_old(self):
        from test_observatory_query import fixture
        self.assertTrue(hasattr(M, 'retain_previous_snapshot'), 'previous-generation publication is not implemented')
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(M, 'APP', Path(directory)):
                M.retain_previous_snapshot(fixture())
                target = Path(directory) / 'previous-snapshot.json'
                previous_bytes = target.read_bytes()
                self.assertEqual(json.loads(previous_bytes)['generation_id'], 'generation-1')
                with self.assertRaises(Exception): M.retain_previous_snapshot({'generation_id': 'bad'})
                self.assertEqual(target.read_bytes(), previous_bytes)

    def test_live_query_code_drift_does_not_restart_a_process(self):
        with tempfile.TemporaryDirectory() as directory:
            app = Path(directory)
            (app / 'live_server.py').write_text('server bytes')
            (app / 'observatory_query.py').write_text('query bytes')
            health = {'service': 'zhixing-dashboard-live', 'read_only': True, 'bind': '127.0.0.1',
                      'pid': 123, 'script_sha256': M.digest(b'server bytes'), 'query_code_sha256': 'old-query-hash'}
            with patch.object(M, 'APP', app), patch.object(M, 'build_opener') as opener, patch.object(M.subprocess, 'Popen') as process:
                opener.return_value.open.return_value.__enter__.return_value.read.return_value = json.dumps(health).encode()
                result = M.ensure_local_server()
                self.assertEqual(result['status'], 'SOURCE_DRIFT')
                process.assert_not_called()

    def test_publication_discards_only_duplicate_raw_strategy(self):
        data={"live_sources":{"strategy":{"counts":{"runs":200},"records":{"runs":["raw"]}},"workflow":{"active_runs":[]}},
              "strategic":{"trace":{"nodes":[{"id":"run:one"}]},"records":{"runs":["preserved"]}}}
        M.prepare_publication(data)
        self.assertNotIn("strategy",data["live_sources"])
        self.assertIn("workflow",data["live_sources"])
        self.assertEqual(data["strategic"]["records"]["runs"],["preserved"])
        self.assertEqual(data["strategic"]["collection_counts"],{"runs":200})
    def test_strategy_failure_after_compaction_is_still_stale(self):
        old={**SEED,"strategic":{"observed_at":T},"live_sources":{},"source_states":{"strategy":{"last_success_at":T}}}
        data=M.apply_results(old,[("strategy",None,"TimeoutExpired")],T)
        self.assertEqual(data["source_states"]["strategy"]["status"],"STALE_UNAVAILABLE")
    def test_source_alias_roundtrip_keeps_last_good_portfolio(self):
        old=M.apply_results(SEED,[("portfolio",dict(SEED["portfolio"],observed_at=T),None)],T)
        M.prepare_publication(old)
        self.assertNotIn("portfolio",old["live_sources"])
        self.assertEqual(old["source_aliases"]["portfolio"],"/portfolio")
        result=M.apply_results(old,[("portfolio",None,"TimeoutExpired")],"2026-09-08T03:00:00Z")
        self.assertEqual(result["portfolio"],old["portfolio"])
        self.assertEqual(result["source_states"]["portfolio"]["last_success_at"],T)
        self.assertEqual(result["source_states"]["portfolio"]["status"],"STALE_UNAVAILABLE")
    def test_strategy_partial_is_not_a_successful_full_observation(self):
        value={"schema":"zhixing-strategy-sources/v1","state":"PARTIAL","partial":True,"observed_at":T,
               "source_states":[{"id":"missing","status":"ERROR"}],"documents":[],"records":{}}
        result=M.apply_results(SEED,[("strategy",value,None)],T)
        self.assertEqual(result["source_states"]["strategy"]["status"],"PARTIAL")
        self.assertIsNone(result["source_states"]["strategy"]["last_success_at"])
        self.assertEqual(result["live_sources"]["strategy"],value)
    def test_invalid_strategy_schema_keeps_previous_observation(self):
        good={"schema":"zhixing-strategy-sources/v1","state":"OBSERVED","observed_at":T,"source_states":[],"documents":[],"records":{}}
        previous=M.apply_results(SEED,[("strategy",good,None)],T)
        result=M.apply_results(previous,[("strategy",{},None)],"2026-09-08T03:00:00Z")
        self.assertEqual(result["live_sources"]["strategy"],good)
        self.assertEqual(result["source_states"]["strategy"]["status"],"STALE_UNAVAILABLE")
    def test_bet_projection_preserves_references_not_commands_or_notes(self):
        source={"id":"BET-X","status":"done","retro":"required","verify":["PRIVATE COMMAND"],
                "done_when":["PRIVATE DETAILS"],"accepted_specifications":[{"spec_ref":"docs/spec.md","spec_version":"1","content_digest":"a"*64,"decision_ref":"receipt://accept","secret":"PRIVATE SECRET"}],
                "completion_evidence":{"overall_state":"delivery_accepted","axes":{"value":{"status":"NOT_PROVEN","evidence":{"canary":{"ref":"docs/evidence.md","sha256":"b"*64,"notes":"PRIVATE NOTES"}}}}}}
        projected=M.project_bet(source)
        self.assertEqual(projected["retro"],"required")
        self.assertEqual(projected["verify_count"],1)
        self.assertEqual(projected["completion_evidence"]["axes"]["value"]["status"],"NOT_PROVEN")
        self.assertEqual(projected["completion_evidence"]["axes"]["value"]["evidence_refs"][0]["ref"],"docs/evidence.md")
        self.assertNotIn("PRIVATE",json.dumps(projected))
    def test_bet_projection_missing_completion_not_fabricated(self):
        projected=M.project_bet({"id":"BET-X"})
        self.assertIsNone(projected["completion_evidence"])
        self.assertEqual(projected["accepted_specifications"],[])
    def test_bet_projection_sanitizes_nested_and_malformed_fields(self):
        source={"id":"BET-X","title":{"body":"PRIVATE TITLE"},"goal":["PRIVATE GOAL"],
                "depends_on":["BET-A",{"private_prompt":"PRIVATE DEP"},"x"*3000],
                "portfolio_binding":{"campaign_ref":"CMP-1","objective_refs":["OBJ-1",{"body":"PRIVATE OBJ"}],
                    "kr_refs":["KR-1"],"milestone_refs":["MS-1"],"parent_bet":"BET-P",
                    "private_prompt":"PRIVATE BINDING","body":"PRIVATE BODY","executed_commands":["PRIVATE COMMAND"]},
                "retro":{"required":True,"ref":"retro://BET-X","path":"docs/retro.md",
                    "body":"PRIVATE RETRO","executed_commands":["PRIVATE COMMAND"]},
                "accepted_specifications":{"spec_ref":"PRIVATE SPEC"},
                "completion_evidence":{"overall_state":{"body":"PRIVATE STATE"},"axes":["PRIVATE AXES"]}}
        projected=M.project_bet(source)
        self.assertIsNone(projected["title"])
        self.assertIsNone(projected["goal"])
        self.assertEqual(projected["depends_on"],["BET-A","x"*2048])
        self.assertEqual(projected["portfolio_binding"],{"campaign_ref":"CMP-1","objective_refs":["OBJ-1"],
            "kr_refs":["KR-1"],"milestone_refs":["MS-1"],"parent_bet":"BET-P"})
        self.assertEqual(projected["retro"],{"required":True,"ref":"retro://BET-X","path":"docs/retro.md"})
        self.assertEqual(projected["accepted_specifications"],[])
        self.assertEqual(projected["completion_evidence"]["axes"],{})
        self.assertNotIn("PRIVATE",json.dumps(projected))
    def test_portfolio_nonterminal_uses_same_sanitized_projection(self):
        ledger={"meta":{"total_bets":1},"bets":[{"id":"BET-X","title":"Safe","status":"planned",
            "portfolio_binding":{"campaign_ref":"CMP-1","objective_refs":["OBJ-1"],"kr_refs":["KR-1"],
                "private_prompt":"PRIVATE BINDING"},"retro":{"required":True,"body":"PRIVATE RETRO"},
            "executed_commands":["PRIVATE COMMAND"]}],
            "vision":{"id":"VISION-1","statement":"Safe vision","required_objectives":["OBJ-1"],
                "private_prompt":"PRIVATE VISION","context":{"body":"PRIVATE CONTEXT"}},
            "objectives":[{"id":"OBJ-1","statement":"Safe objective","required":True,
                "key_results":[{"id":"KR-1","metric":"safe_metric","status":"unmeasured",
                    "baseline":{"status":"unmeasured","value":{"body":"PRIVATE NUMBER"},
                        "private_prompt":"PRIVATE BASELINE"},"target":{"operator":"gte","value":1},
                    "evidence_refs":["receipt://safe"]}]}],"campaigns":[],"milestones":[]}
        with patch.object(M,"run_cmd",side_effect=["a"*40,json.dumps(ledger)]):
            result=M.probe_portfolio()
        self.assertEqual(result["nonterminal"][0],M.project_bet(ledger["bets"][0]))
        self.assertEqual(result["objectives"][0]["key_results"][0]["baseline"]["value"],None)
        self.assertNotIn("PRIVATE",json.dumps({k:result[k] for k in ("nonterminal","vision","objectives")}))
    def test_report_persistence_only_uses_app_artifacts(self):
        from test_strategy_reports import fixture
        with tempfile.TemporaryDirectory() as root:
            with patch.object(M,"APP",Path(root)):
                data={"strategic":fixture(),"generated_at":T}
                M.publish_strategy_artifacts(data)
                self.assertEqual(data["strategic"]["reports"]["publication"]["status"],"PUBLISHED")
                self.assertTrue((Path(root)/"reports/current.json").is_file())
                self.assertTrue((Path(root)/"strategy-history.json").is_file())
    def test_invalid_history_preserved_and_report_marked_degraded(self):
        from test_strategy_reports import fixture
        with tempfile.TemporaryDirectory() as root:
            app=Path(root);history=app/"strategy-history.json";history.write_bytes(b'INVALID HISTORY')
            with patch.object(M,"APP",app):
                data={"strategic":fixture(),"generated_at":T}
                M.publish_strategy_artifacts(data)
                self.assertEqual(history.read_bytes(),b'INVALID HISTORY')
                self.assertEqual(data["strategic"]["reports"]["publication"]["status"],"DEGRADED")
                self.assertEqual(data["strategic"]["reports"]["history"]["state"],"UNAVAILABLE")
    def test_semantically_invalid_history_is_preserved_without_raw_error_echo(self):
        from test_strategy_reports import fixture
        from strategy_reports import SCHEMA, update_history
        cases=(("observed_at","PRIVATE malformed timestamp"),("metrics",["PRIVATE metric body"]))
        for field,value in cases:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as root:
                app=Path(root);history=app/"strategy-history.json"
                point=update_history([],fixture(),T)[0]
                point[field]=value
                original=json.dumps({"schema":SCHEMA,"points":[point]}).encode()
                history.write_bytes(original)
                with patch.object(M,"APP",app):
                    data={"strategic":fixture(),"generated_at":"2026-09-08T03:00:00Z"}
                    M.publish_strategy_artifacts(data)
                reports=data["strategic"]["reports"]
                self.assertEqual(history.read_bytes(),original)
                self.assertEqual(reports["publication"]["status"],"DEGRADED")
                self.assertEqual(reports["history"]["state"],"UNAVAILABLE")
                self.assertNotIn("PRIVATE",json.dumps(reports))
    def test_strategy_probe_failure_keeps_old_time_and_hides_radar_point(self):
        previous={"strategic":{"schema":"strategic-observatory/v1","state":"OBSERVED","observed_at":T,
                    "metrics":[{"id":"coverage","current":.2,"verdict":"OBSERVED","normalization":{"score":.2}}],"source_states":[]}}
        data={"source_states":{"strategy":{"status":"STALE_UNAVAILABLE","last_attempt_at":"2026-09-08T03:00:00Z"}},"live_sources":{}}
        M.integrate_strategy(data,previous)
        self.assertEqual(data["strategic"]["observed_at"],T)
        self.assertEqual(data["strategic"]["state"],"STALE_UNAVAILABLE")
        self.assertEqual(data["strategic"]["metrics"][0]["current"],.2)
        self.assertIsNone(data["strategic"]["metrics"][0]["normalization"]["score"])
        self.assertEqual(previous["strategic"]["metrics"][0]["normalization"]["score"],.2)
    def test_catalog_partial_keeps_last_good_and_does_not_advance_success(self):
        good={"observed_at":T,"state":"OBSERVED","partial":False,"projects":[{"id":"known"}]}
        first=M.apply_results(SEED,[("catalog",good,None)],T)
        partial={"observed_at":"2026-09-08T02:05:00Z","state":"PARTIAL","partial":True,"projects":[],"errors":[{"reason":"schema missing"}]}
        result=M.apply_results(first,[("catalog",partial,None)],partial["observed_at"])
        self.assertEqual(result["catalog"]["projects"],good["projects"])
        self.assertEqual(result["source_states"]["catalog"]["status"],"STALE_PARTIAL")
        self.assertEqual(result["source_states"]["catalog"]["last_success_at"],T)
        self.assertEqual(result["catalog"]["observed_at"],T)
        self.assertIn("catalog",result["refresh"]["failed_sources"])
    def test_first_partial_catalog_is_not_success(self):
        partial={"observed_at":T,"state":"PARTIAL","partial":True,"projects":[],"errors":[{"reason":"schema missing"}]}
        result=M.apply_results(SEED,[("catalog",partial,None)],T)
        self.assertEqual(result["source_states"]["catalog"]["status"],"PARTIAL")
        self.assertIsNone(result["source_states"]["catalog"]["last_success_at"])
        self.assertEqual(result["catalog"]["state"],"PARTIAL")
    def test_server_launch_failure_returns_unavailable_without_escaping(self):
        with tempfile.TemporaryDirectory() as root:
            app=Path(root)
            (app/"live_server.py").touch()
            with patch.object(M,"APP",app), patch.object(M,"build_opener") as opener, patch.object(M.socket,"socket") as sock, patch.object(M.subprocess,"Popen",side_effect=OSError("launch rejected")):
                opener.return_value.open.side_effect=OSError("no service")
                sock.return_value.__enter__.return_value.connect_ex.return_value=1
                value=M.ensure_local_server()
            self.assertEqual(value["status"],"UNAVAILABLE")
            self.assertEqual(value["reason"],"owned_server_launch_error")
            self.assertFalse((app/"server-process.json").exists())
    def test_raw_transport_bytes_preserved(self):
        p=subprocess.CompletedProcess([],0,stdout=b"abc\n\n",stderr=b"")
        with patch.object(M.subprocess,"run",return_value=p):
            self.assertEqual(M.run_cmd(["/bin/unused"],json_output=False,strip=False),"abc\n\n")
    def test_empty_workflow_schema_rejected(self):
        with patch.object(M,"run_cmd",return_value={}):
            with self.assertRaises(ValueError):M.probe_workflow()
    def test_workflow_probe_uses_observe_and_bounded_run_lock_projection(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            runs = workspace / '.omo/_delivery/agent-workflows/runs'; runs.mkdir(parents=True)
            locks = workspace / '.omo/_delivery/agent-workflows/locks'; locks.mkdir(parents=True)
            (runs / 'run-active.yaml').write_text('run_id: run-active\nstatus: active\nactor: agent-a\nworkflow_id: observer-audit\n')
            (runs / 'run-closed.yaml').write_text('run_id: run-closed\nstatus: ok\n')
            (locks / 'observer-readonly.lock.yaml').write_text(
                'run_id: run-active\nactor: agent-a\nscope: observer-readonly\n'
                'last_heartbeat: 2026-09-08T01:59:00Z\nexpires_at: 2026-09-08T03:00:00Z\n')
            observed = {'ok': True, 'decision': 'continue', 'run_count': 2, 'lock_count': 1,
                        'ledger': '.omo/_delivery/agent-workflows/events.jsonl', 'findings': []}
            with patch.object(M, 'WORKSPACE', workspace), patch.object(M, 'run_cmd', return_value=observed) as call:
                result = M.probe_workflow()
            self.assertIn('observe', call.call_args.args[0])
            self.assertNotIn('status', call.call_args.args[0])
            self.assertEqual(result['active_runs'][0]['id'], 'run-active')
            self.assertEqual(result['live_locks'], 1)
            self.assertEqual(result['stale_locks'], 0)
            self.assertEqual(result['locks'][0]['scope'], 'observer-readonly')
            self.assertTrue(result['compliance_ok'])
    def test_nested_references_summary(self):
        with patch.object(M,"run_cmd",return_value={"ok":False,"summary":{"dead_refs":7}}):
            self.assertEqual(M.probe_references()["dead_refs"],7)
    def test_orca_sensitive_nested_fields_never_copied(self):
        raw={"ok":True,"result":{"app":{"running":True},"runtime":{"appVersion":"3","state":"ready","reachable":True,"credentials":{"token":"SYNTHETIC_SENTINEL"}}}}
        with patch.object(M,"run_cmd",return_value=raw):
            value=M.probe_orca()
        self.assertEqual(value["version"],"3")
        self.assertNotIn("SYNTHETIC_SENTINEL",json.dumps(value))
    def test_failure_retains_success_time_and_marks_rows_stale(self):
        w={"observed_at":T,"active_runs":[{"id":"test-run","status":"active","name":"test-run"}],"live_locks":2,"stale_locks":0}
        first=M.apply_results(SEED,[("workflow",w,None)],T)
        failed=M.apply_results(first,[("workflow",None,"TimeoutExpired")],"2026-09-08T02:05:00Z")
        self.assertEqual(failed["source_states"]["workflow"]["last_success_at"],T)
        self.assertEqual(failed["live_sources"]["workflow"],w)
        self.assertIn("STALE",failed["live_agents"][0]["status"])
        self.assertEqual(failed["live_agents"][0]["observed_at"],T)
        self.assertIn("STALE_UNAVAILABLE",failed["current_findings"][1][1])
    def test_first_failure_not_zero_agents(self):
        d=M.apply_results(SEED,[("workflow",None,"TimeoutExpired"),("multica",None,"RuntimeError")],T)
        cards=d["runtime"]["runtime_cards"]
        self.assertTrue(all(c["status"]=="STALE / UNAVAILABLE" for c in cards if c["source"] in ("workflow","multica")))
        self.assertIn("未知",d["current_findings"][1][1])
        self.assertEqual(d["live_agents"],[])
    def test_portfolio_provenance_moves_together(self):
        p=dict(SEED["portfolio"],sha="a"*40,ledger_sha256="b"*64,source="github://new-fixed-ref",observed_at=T)
        d=M.apply_results(SEED,[("portfolio",p,None)],T)
        self.assertEqual(d["metadata"]["source_digests"]["ledger"],"b"*64)
        self.assertEqual(d["metadata"]["source_refs"][0],"github://new-fixed-ref")
    def test_ruflo_probe_never_calls_cli(self):
        with patch.object(M,"run_cmd",side_effect=AssertionError("CLI forbidden")):
            r=M.probe_ruflo()
        self.assertEqual(r["cli_commands_invoked"],[])
        self.assertEqual(r["inventory"],"UNPROVABLE")
    def test_embedded_generation_identical_and_escaped(self):
        d=M.apply_results(SEED,[],T);d["probe"]="</script><script>evil</script>"
        rendered=M.render(d,'<script id="snapshot">__SNAPSHOT_JSON__</script>')
        self.assertNotIn("</script><script>evil",rendered)
        self.assertEqual(json.loads(rendered.split(">",1)[1].rsplit("</script>",1)[0]),d)
    def test_repeated_rf0_not_duplicated(self):
        d=M.apply_results(SEED,[],T)
        d=M.apply_results(d,[],T)
        self.assertEqual(sum(g["id"]=="RF0" for g in d["roadmap"]["gates"]),1)
    def test_successful_read_does_not_promote_admission(self):
        d=M.apply_results(SEED,[("ruflo",{"installed":True,"version":"3","observed_at":T},None)],T)
        self.assertIn("未准入",next(g for g in d["runtime"]["gates"] if g["id"]=="RF0")["verdict"])
if __name__=="__main__":unittest.main(verbosity=2)
