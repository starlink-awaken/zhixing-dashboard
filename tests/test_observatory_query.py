"""Next-generation observer contract tests; staged before production promotion."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "observatory_query.py"
STAMP = '2026-09-08T06:00:00Z'


def fixture():
    source = {'path': 'repo://docs/plans/3y-bet-ledger.yaml', 'sha256': 'a' * 64,
              'observed_at': STAMP, 'hash_scope': 'full_file'}
    nodes = [
        {'id': 'vision:v', 'kind': 'vision', 'title': '愿景', 'status': 'declared',
         'evidence_class': 'remote_declaration', 'source': source, 'facts': {}},
        {'id': 'bet:BET-TEST-1', 'kind': 'bet', 'title': '修复入门链', 'status': 'candidate',
         'evidence_class': 'remote_declaration', 'source': source,
         'facts': {'owner': 'test-owner', 'raw_id': 'BET-TEST-1', 'objective': '安全的观察入口',
                   'password': 'PRIVATE_SENTINEL', 'prompt': 'PRIVATE_SENTINEL'}},
        {'id': 'kr:one', 'kind': 'kr', 'title': '已声明的指标', 'status': 'proven',
         'evidence_class': 'remote_declaration', 'source': source, 'facts': {'current': None}},
        {'id': 'skill:example', 'kind': 'skill', 'title': '安全读取', 'status': 'declared',
         'evidence_class': 'metadata_only', 'source': dict(source, hash_scope='prefix:123'),
         'facts': {'description': '读取元数据'}},
    ]
    return {'generation_id': 'generation-1', 'generated_at': STAMP, 'observed_at': STAMP,
            'source_states': {'portfolio': {'status': 'OK', 'last_success_at': STAMP},
                              'reference_cell': {'status': 'OK', 'last_success_at': STAMP}},
            'reference_cell': {'state': 'OBSERVED', 'observed_at': STAMP, 'latest': {
                'id': 'direct-local-r0-probe-01', 'result': 'PASS', 'status': 'R0_CANARY',
                'summary_sha256': 'c' * 64, 'ledger_bound': False,
                'value_indicator_policy': False, 'external_side_effects': 'disabled',
                'workspace_writes': 0, 'observed_at': STAMP,
                'cell': {'state': 'completed', 'handoff_count': 2,
                         'roles': ['planner', 'executor', 'verifier']},
                'execution': {'backend': 'local', 'risk': 'R0', 'completed': True,
                              'action': 'read_file', 'source': 'ARCHITECTURE.md'},
                'verification': {'verdict': 'accept', 'score': 0.93},
                'mesh': {'final_state': 'verified', 'event_count': 9,
                         'receipt_schema': 'sandbox-tool-receipt/v1',
                         'replay_status': 'replayed', 'replay_event_count_delta': 0},
                'qualification_state': 'R0_CANARY_VERIFIED',
                'freshness': {'state': 'FRESH', 'age_seconds': 30, 'ttl_seconds': 3600}},
                'records': []},
            'environment_evidence': {'state': 'OBSERVED', 'records': [{
                'id': 'a1-r0-01', 'gate_id': 'A1', 'result': 'PARTIAL',
                'qualification_state': 'A1_R0_BRANCH_ADMISSION_VERIFIED',
                'full_gate_state': 'NOT_PROVEN', 'summary_sha256': 'd' * 64,
                'value_indicator_policy': False, 'external_side_effects': 'disabled',
                'workspace_writes': 0, 'proven': ['branch-contract'],
                'missing': ['formal-release'], 'observed_at': STAMP,
                'freshness': {'state': 'FRESH', 'age_seconds': 0, 'ttl_seconds': 86400}}]},
            'runtime': {'gates': [{'id': 'A1', 'verdict': 'FAIL', 'summary': '引用不一致',
                                   'observed_at': STAMP, 'next': '读取精确合同'}]},
            'role_design': [['Principal', '目的裁决', '目的', '不承担派工']],
            'live_agents': [], 'documents': [], 'catalog': {'projects': [], 'capabilities': [],
                                                          'bos_services': [], 'sources': []},
            'strategic': {'state': 'PARTIAL', 'documents': [], 'source_states': [],
              'trace': {'nodes': nodes, 'edges': [
                {'from': 'vision:v', 'to': 'bet:BET-TEST-1', 'relation': 'owns', 'relation_basis': 'explicit_field', 'source': source},
                {'from': 'bet:BET-TEST-1', 'to': 'kr:one', 'relation': 'measures', 'relation_basis': 'explicit_field', 'source': source},
                {'from': 'kr:one', 'to': 'vision:v', 'relation': 'feedback', 'relation_basis': 'advisory_plan', 'source': source},
                {'from': 'bet:BET-TEST-1', 'to': 'missing:x', 'relation': 'references', 'relation_basis': 'explicit_field', 'source': source}],
                'gaps': [{'id': 'gap:missing', 'kind': 'missing_reference', 'title': '缺引用',
                          'entity_id': 'bet:BET-TEST-1', 'next_action': '补权威引用', 'source': source}],
                'scope': {'truncated': False}},
              'metrics': [{'id': 'm1', 'title': '价值', 'verdict': 'UNMEASURED', 'current': None,
                           'dimension': 'value', 'evidence_class': 'unmeasured', 'source_refs': []}],
              'proposals': [], 'model': {'macro': {'nodes': [], 'edges': []}, 'loops': [], 'contradictions': []},
              'reports': {}, 'knowledge': {}, 'records': {}}}


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if MODULE.exists():
            spec = importlib.util.spec_from_file_location('observatory_query', MODULE)
            cls.mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.mod)

    def setUp(self):
        self.assertTrue(MODULE.is_file(), 'bounded observer query module is not implemented')
        self.data = fixture()
        self.index = self.mod.ObservationIndex(self.data, observed_now=STAMP)

    def test_manifest_is_discovery_not_context_or_role_authority(self):
        result = self.index.query('manifest', {})
        self.assertTrue(result['read_only'])
        self.assertFalse(result['role_is_authority'])
        self.assertEqual(result['authorization_mode'], 'single-user-loopback')
        self.assertFalse(result['data']['execution_enabled'])
        for name in ('summary', 'search', 'entity', 'neighbors', 'brief', 'controls', 'changes'):
            self.assertIn(name, result['data']['operations'])
        self.assertNotIn('ContextPack', result.get('kind', ''))

    def test_reference_cell_canary_is_searchable_and_summary_keeps_qualification_boundary(self):
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        summary = index.query('summary', {})['data']['reference_cell']
        self.assertEqual(summary['status'], 'R0_CANARY')
        self.assertFalse(summary['ledger_bound'])
        self.assertFalse(summary['value_indicator_policy'])
        rows = index.query('search', {'q': 'direct-local-r0', 'kind': 'reference_cell_canary'})['data']
        self.assertEqual(rows['total_known'], 1)
        entity = rows['items'][0]
        self.assertEqual(entity['declared_status'], 'R0_CANARY')
        self.assertEqual(entity['proof_state'], 'UNPROVABLE')
        self.assertEqual(entity['freshness']['state'], 'FRESH')
        self.assertEqual(entity['observed_at'], STAMP)
        self.assertFalse(entity['instruction_capable'])

    def test_reference_cell_source_freshness_is_separate_from_canary_execution_age(self):
        latest = self.data['reference_cell']['latest']
        latest['observed_at'] = '2026-09-01T00:00:00Z'
        latest['freshness'] = {'state': 'STALE', 'age_seconds': 604800, 'ttl_seconds': 3600}
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        entity = index.query('entity', {'id': 'reference_cell_canary:direct-local-r0-probe-01'})['data']['entity']
        self.assertEqual(entity['freshness']['state'], 'FRESH')
        self.assertEqual(entity['facts']['freshness']['state'], 'STALE')
        self.assertEqual(entity['facts']['observed_at'], '2026-09-01T00:00:00Z')

    def test_execution_environment_evidence_is_searchable_but_not_full_gate_proof(self):
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        summary = index.query('summary', {})['data']['environment_evidence']
        self.assertEqual(summary[0]['full_gate_state'], 'NOT_PROVEN')
        result = index.query('search', {'q': 'a1-r0', 'kind': 'gate_evidence'})['data']
        self.assertEqual(result['total_known'], 1)
        entity = result['items'][0]
        self.assertEqual(entity['declared_status'], 'PARTIAL')
        self.assertEqual(entity['proof_state'], 'UNPROVABLE')
        self.assertFalse(entity['instruction_capable'])

    def test_metadata_search_works_with_exact_count_and_bound_cursor(self):
        first = self.index.query('search', {'q': '', 'kind': 'bet', 'limit': '1'})
        self.assertEqual(first['data']['total_known'], 1)
        self.assertEqual(first['data']['items'][0]['id'], 'bet:BET-TEST-1')
        page = self.index.query('search', {'limit': '1'})
        self.assertIsNotNone(page['data']['next_cursor'])
        following = self.index.query('search', {'limit': '1', 'cursor': page['data']['next_cursor']})
        self.assertNotEqual(page['data']['items'][0]['id'], following['data']['items'][0]['id'])
        with self.assertRaises(self.mod.QueryError) as raised:
            self.index.query('search', {'q': 'changed', 'limit': '1', 'cursor': page['data']['next_cursor']})
        self.assertEqual(raised.exception.status, 400)

    def test_generation_change_and_invalid_parameters_fail_closed(self):
        for params in ({'generation': 'old'}, {'limit': '0'}, {'limit': '5000'}, {'unknown': 'x'},
                       {'q': 'x' * 1000}, {'limit': True}):
            with self.subTest(params=params), self.assertRaises(self.mod.QueryError):
                self.index.query('search', params)
        other = self.mod.ObservationIndex(dict(self.data, generation_id='generation-2'), observed_now=STAMP)
        cursor = self.index.query('search', {'limit': '1'})['data']['next_cursor']
        with self.assertRaises(self.mod.QueryError) as raised:
            other.query('search', {'limit': '1', 'cursor': cursor})
        self.assertEqual(raised.exception.status, 409)

    def test_declared_proven_is_not_verified_and_scope_is_preserved(self):
        row = self.index.query('entity', {'id': 'kr:one'})['data']['entity']
        self.assertEqual(row['declared_status'], 'proven')
        self.assertEqual(row['proof_state'], 'UNPROVABLE')
        skill = self.index.query('entity', {'id': 'skill:example'})['data']['entity']
        self.assertEqual(skill['source']['hash_scope'], 'prefix:123')
        self.assertFalse(skill['instruction_capable'])

    def test_actual_source_age_not_newest_snapshot_sets_entity_freshness(self):
        self.data['strategic']['trace']['nodes'][1]['source'] = dict(
            self.data['strategic']['trace']['nodes'][1]['source'], observed_at='2026-09-01T00:00:00Z')
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        entity = index.query('entity', {'id': 'bet:BET-TEST-1'})['data']['entity']
        self.assertEqual(entity['freshness']['state'], 'STALE')
        unknown = index.query('entity', {'id': 'metric:m1'})['data']['entity']
        self.assertEqual(unknown['freshness']['state'], 'UNKNOWN')

    def test_duplicate_identity_is_ambiguous_not_first_record(self):
        self.data['strategic']['trace']['nodes'].append(copy.deepcopy(self.data['strategic']['trace']['nodes'][1]))
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        with self.assertRaises(self.mod.QueryError) as raised:
            index.query('entity', {'id': 'bet:BET-TEST-1'})
        self.assertEqual(raised.exception.status, 409)
        self.assertEqual(raised.exception.code, 'AMBIGUOUS')

    def test_neighbors_are_cycle_safe_bounded_and_keep_missing_refs(self):
        result = self.index.query('neighbors', {'id': 'bet:BET-TEST-1', 'depth': '2', 'direction': 'both', 'limit': '1'})
        self.assertLessEqual(len(result['data']['items']), 1)
        self.assertTrue(any(e['relation_basis'] == 'explicit_field' for e in result['data']['edges']))
        self.assertIn('missing:x', result['data']['unresolved_refs'])
        self.assertTrue(result['data']['truncated'])
        with self.assertRaises(self.mod.QueryError):
            self.index.query('neighbors', {'id': 'vision:v', 'depth': '100'})

    def test_brief_preserves_boundaries_and_honest_budget_omissions(self):
        for i in range(50):
            self.data['strategic']['trace']['nodes'].append({
                'id': 'extra:' + str(i), 'kind': 'evidence', 'title': '很长资料' * 100,
                'source': {'path': 'repo://safe/' + str(i), 'observed_at': STAMP}, 'facts': {}})
            self.data['strategic']['trace']['edges'].append({'from': 'bet:BET-TEST-1',
                'to': 'extra:' + str(i), 'relation': 'evidence', 'relation_basis': 'explicit_field'})
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        result = index.query('brief', {'id': 'bet:BET-TEST-1', 'lens': 'executor', 'budget_bytes': '4096'})
        self.assertLessEqual(len(json.dumps(result, ensure_ascii=False, separators=(',', ':')).encode()), 4096)
        self.assertFalse(result['data']['sufficient_for_write'])
        self.assertFalse(result['data']['is_context_pack'])
        self.assertTrue(result['data']['stop_conditions'])
        self.assertTrue(result['data']['omissions'])
        self.assertEqual(result['data']['token_count']['state'], 'UNMEASURED')
        with self.assertRaises(self.mod.QueryError):
            index.query('brief', {'id': 'vision:v', 'lens': 'sudo-principal'})

    def test_controls_never_become_executable_from_observed_status(self):
        self.data['runtime']['gates'][0]['verdict'] = 'PASS'
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        rows = index.query('controls', {})['data']['items']
        self.assertGreaterEqual(len(rows), 4)
        self.assertTrue(all(row['execution_enabled'] is False for row in rows))
        self.assertTrue(all(row['canonical_owner'] for row in rows))

    def test_metric_pass_without_numeric_source_proof_stays_unprovable(self):
        metric = self.data['strategic']['metrics'][0]
        metric.update(verdict='PASS', evidence_class='unmeasured', current=None)
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        row = index.query('entity', {'id': 'metric:m1'})['data']['entity']
        self.assertEqual(row['declared_status'], 'PASS')
        self.assertEqual(row['proof_state'], 'UNPROVABLE')

    def test_only_existing_numeric_evidence_vocabulary_can_show_observation_proof(self):
        metric = self.data['strategic']['metrics'][0]
        metric.update(verdict='OBSERVED', evidence_class='proven_numeric', current=2,
                      observed_at=STAMP, source_refs=[{'path': 'evidence://observation', 'sha256': 'b' * 64, 'hash_scope': 'full_file'}])
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        row = index.query('entity', {'id': 'metric:m1'})['data']['entity']
        self.assertEqual(row['proof_state'], 'SOURCE_NUMERIC_OBSERVATION')
        self.assertIn('not_independent_reverification', row['proof_basis'])
        metric['evidence_class'] = 'proven'
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        self.assertEqual(index.query('entity', {'id': 'metric:m1'})['data']['entity']['proof_state'], 'UNPROVABLE')

    def test_invalid_time_objects_do_not_escape_metadata_boundary(self):
        self.data['generated_at'] = {'body': 'PRIVATE_SENTINEL'}
        self.data['strategic']['trace']['nodes'][1]['observed_at'] = {'body': 'PRIVATE_SENTINEL'}
        self.data['strategic']['trace']['nodes'][1]['source']['observed_at'] = {'path': 'PRIVATE_SENTINEL'}
        self.data['source_states']['portfolio']['last_attempt_at'] = {'body': 'PRIVATE_SENTINEL'}
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        for operation, params in [('summary', {}), ('entity', {'id': 'bet:BET-TEST-1'})]:
            result = index.query(operation, params)
            self.assertNotIn('PRIVATE_SENTINEL', json.dumps(result))
            self.assertIsNone(result['generated_at'])
        self.assertEqual(index.query('entity', {'id': 'bet:BET-TEST-1'})['data']['entity']['freshness']['state'], 'UNKNOWN')

    def test_empty_proof_ref_is_not_source_numeric_observation(self):
        self.data['strategic']['metrics'][0].update(
            verdict='OBSERVED', evidence_class='proven_numeric', current=2, observed_at=STAMP, source_refs=[{}])
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        self.assertEqual(index.query('entity', {'id': 'metric:m1'})['data']['entity']['proof_state'], 'UNPROVABLE')

    def test_metric_declaration_observation_and_freshness_never_overwrite_each_other(self):
        metric = self.data['strategic']['metrics'][0]
        metric.update(observed_at='2026-09-01T00:00:00Z', facts={'declared_status': 'proven'})
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        row = index.query('entity', {'id': 'metric:m1'})['data']['entity']
        self.assertEqual(row['declared_status'], 'proven')
        self.assertEqual(row['observed_status'], 'UNMEASURED')
        self.assertEqual(row['proof_state'], 'UNMEASURED')
        self.assertEqual(row['freshness']['state'], 'STALE')

    def test_explicit_raw_id_gaps_are_in_entity_and_brief(self):
        node = self.data['strategic']['trace']['nodes'][1]
        node['facts']['raw_id'] = 'raw-bet-id'
        self.data['strategic']['trace']['gaps'][0]['entity_id'] = 'raw-bet-id'
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        result = index.query('entity', {'id': node['id']})['data']
        self.assertEqual(result['gaps'][0]['association_basis'], 'explicit_raw_id')
        brief = index.query('brief', {'id': node['id']})['data']
        self.assertEqual(brief['applicable_gaps'][0]['id'], 'gap:missing')
        self.assertTrue(brief['unknowns'])

    def test_source_digest_change_is_not_hidden_as_a_sampling_only_change(self):
        before = self.mod.ObservationIndex(fixture(), observed_now=STAMP)
        data = fixture(); data['generation_id'] = 'generation-2'
        data['strategic']['trace']['nodes'][1]['source'] = dict(data['strategic']['trace']['nodes'][1]['source'], sha256='b' * 64)
        after = self.mod.ObservationIndex(data, observed_now=STAMP); after.previous = before
        result = after.query('changes', {'from_generation': before.generation})['data']
        self.assertIn('bet:BET-TEST-1', result['source_changed'])

    def test_huge_optional_neighbor_is_omitted_before_response_size_guard(self):
        node = {'id': 'big:1', 'kind': 'evidence', 'title': 'big', 'source': {},
                'facts': {'description': 'x' * 150000}}
        self.data['strategic']['trace']['nodes'].append(node)
        self.data['strategic']['trace']['edges'].append({'from': 'bet:BET-TEST-1', 'to': 'big:1',
            'relation': 'evidence', 'relation_basis': 'explicit_field'})
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        result = index.query('brief', {'id': 'bet:BET-TEST-1', 'budget_bytes': '4096'})
        self.assertLessEqual(len(self.mod.json_bytes(result)), 4096)
        self.assertTrue(result['data']['omissions'])

    def test_invalid_trace_shape_is_not_an_empty_project(self):
        for key in ('nodes', 'edges'):
            data = fixture(); data['strategic']['trace'][key] = {}
            with self.subTest(key=key), self.assertRaises(self.mod.QueryError):
                self.mod.ObservationIndex(data)

    def test_architecture_objects_and_declared_edges_are_queryable_without_becoming_runtime(self):
        self.data['strategic']['model'] = {'macro': {'nodes': [
            {'id': 'S1', 'label': '主权', 'band': 'sovereignty', 'source_key': 'W', 'kind': 'logical_system'},
            {'id': 'S2', 'label': '运行', 'band': 'core_systems', 'source_key': 'W', 'kind': 'logical_system'}],
            'edges': [{'from': 'S1', 'to': 'S2', 'label': 'constrains', 'relation_basis': 'advisory_plan'}]},
            'source_documents': {'W': {'path': 'repo://whitepaper.md', 'sha256': 'a' * 64}}, 'loops': []}
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        entity = index.query('entity', {'id': 'architecture:S1'})['data']['entity']
        self.assertEqual(entity['title'], '主权')
        self.assertEqual(entity['proof_state'], 'UNPROVABLE')
        edges = index.query('neighbors', {'id': 'architecture:S1'})['data']['edges']
        self.assertEqual(edges[0]['relation_basis'], 'advisory_plan')

    def test_provider_and_owner_metadata_are_searchable_without_fulltext_claim(self):
        self.data['catalog']['capabilities'] = [{'id': 'tool-one', 'kind': 'mcp_tool', 'title': 'A tool',
            'provider': 'provider-unique', 'source': 'docs/generated/capability-registry.yaml'}]
        index = self.mod.ObservationIndex(self.data, observed_now=STAMP)
        result = index.query('search', {'q': 'provider-unique'})['data']
        self.assertEqual(result['total_known'], 1)
        self.assertIn('metadata', result['scope'])

    def test_positive_changes_ignore_sampling_time_but_not_actual_values(self):
        previous = self.mod.ObservationIndex(fixture(), observed_now=STAMP)
        changed = fixture(); changed['generation_id'] = 'generation-2'
        changed['strategic']['trace']['nodes'][1]['facts']['objective'] = '新的目标'
        changed['strategic']['trace']['nodes'][2]['source'] = dict(
            changed['strategic']['trace']['nodes'][2]['source'], observed_at='2026-09-08T06:01:00Z')
        index = self.mod.ObservationIndex(changed, observed_now=STAMP)
        index.previous = previous
        result = index.query('changes', {'from_generation': previous.generation})['data']
        self.assertEqual(result['changed'], ['bet:BET-TEST-1'])
        self.assertEqual(result['no_longer_observed'], [])

    def test_real_cli_returns_only_json_and_performs_no_network(self):
        command = [sys.executable, '-B', str(MODULE), 'manifest']
        result = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        parsed = json.loads(result.stdout)
        self.assertTrue(parsed['read_only'])
        self.assertEqual(parsed['data']['api_base'], '/api/v1/')

    def test_nested_sampling_timestamps_do_not_make_semantic_changes(self):
        data = fixture()
        data['strategic']['trace']['nodes'][1]['facts']['source_refs'] = [dict(
            data['strategic']['trace']['nodes'][1]['source'])]
        previous = self.mod.ObservationIndex(data)
        changed = copy.deepcopy(data); changed['generation_id'] = 'generation-2'
        changed['strategic']['trace']['nodes'][1]['facts']['source_refs'][0]['observed_at'] = '2026-09-08T06:02:00Z'
        index = self.mod.ObservationIndex(changed); index.previous = previous
        self.assertEqual(index.query('changes', {'from_generation': previous.generation})['data']['changed'], [])
        changed['strategic']['trace']['nodes'][1]['facts']['updated_at'] = '2026-09-08T06:03:00Z'
        index = self.mod.ObservationIndex(changed); index.previous = previous
        self.assertIn('bet:BET-TEST-1', index.query('changes', {'from_generation': previous.generation})['data']['changed'])

    def test_previous_snapshot_must_be_another_generation(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name); source = root / 'current.json'
            source.write_text(json.dumps(fixture()))
            source.with_name('previous-snapshot.json').write_text(json.dumps(fixture()))
            index = self.mod.SnapshotStore(source).load()
            with self.assertRaises(self.mod.QueryError) as raised:
                index.query('changes', {'from_generation': index.generation})
            self.assertEqual(raised.exception.code, 'RESET_REQUIRED')

    def test_invalid_required_pointer_is_explicitly_missing_not_id_only_success(self):
        self.data['strategic']['documents'] = [{'id': identity, 'path': None, 'sha256': 'bad',
            'observation_scope': 'metadata_only'} for identity in ('ZX-DOC-AGENT-CONTEXT-001', 'ZX-DOC-LIB-ENTRY-001')]
        brief = self.mod.ObservationIndex(self.data).query('brief', {'id': 'bet:BET-TEST-1'})['data']
        self.assertEqual(len(brief['required_missing']), 2)
        self.assertTrue(all(item['validation_state'] == 'INVALID_REFERENCE' for item in brief['common_pointers']))
        self.assertEqual(brief['common_pointers'][0]['observation_scope'], 'metadata_only')

    def test_overflowing_json_numbers_fail_with_defined_error(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / 'current.json'
            path.write_text(json.dumps(fixture())[:-1] + ',"overflow":1e999}')
            with self.assertRaises(self.mod.QueryError) as raised:
                self.mod.SnapshotStore(path).load()
            self.assertEqual(raised.exception.status, 503)

    def test_candidate_explicit_upstream_gap_has_a_navigable_relation(self):
        self.data['strategic']['proposals'] = [{'candidate_key': 'c1', 'title': 'Fix missing reference',
            'upstream_refs': ['gap:missing'], 'formal_bet_id': None}]
        result = self.mod.ObservationIndex(self.data).query('neighbors', {'id': 'review:c1'})['data']
        self.assertIn('gap:missing', [item['id'] for item in result['items']])
        self.assertTrue(any(edge['relation_basis'] == 'explicit_advisory_reference' for edge in result['edges']))

    def test_query_preserves_inputs_excludes_private_fields_and_does_not_execute(self):
        before = copy.deepcopy(self.data)
        with patch('subprocess.Popen', side_effect=AssertionError('query executed a process')):
            outputs = [self.index.query('entity', {'id': 'bet:BET-TEST-1'}),
                       self.index.query('summary', {}), self.index.query('brief', {'id': 'bet:BET-TEST-1'})]
        self.assertEqual(self.data, before)
        self.assertNotIn('PRIVATE_SENTINEL', json.dumps(outputs))
        for output in outputs:
            own = dict(output)
            signature = own.pop('response_digest')
            self.assertEqual(signature, self.mod.content_digest(own))

    def test_absent_history_is_reset_required_not_deleted(self):
        with self.assertRaises(self.mod.QueryError) as raised:
            self.index.query('changes', {'from_generation': 'not-observed'})
        self.assertEqual(raised.exception.code, 'RESET_REQUIRED')

    def test_snapshot_store_rejects_symlink_corruption_and_refreshes_on_replace(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            source = root / 'current.json'
            source.write_text(json.dumps(fixture()))
            store = self.mod.SnapshotStore(source)
            self.assertEqual(store.load().generation, 'generation-1')
            new = dict(fixture(), generation_id='generation-2')
            replacement = root / 'replacement.json'
            replacement.write_text(json.dumps(new)); replacement.replace(source)
            self.assertEqual(store.load().generation, 'generation-2')
            source.write_text('bad-json')
            with self.assertRaises(self.mod.QueryError): store.load()
            source.unlink(); source.symlink_to(replacement)
            with self.assertRaises(self.mod.QueryError): store.load()


if __name__ == '__main__':
    unittest.main(verbosity=2)
