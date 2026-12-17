import copy
import importlib.util
import json
from pathlib import Path
import unittest

MODULE = Path(__file__).resolve().parents[1] / "strategy_reports.py"
STAMP = '2026-09-08T03:00:00Z'


def fixture(value=0.0):
    return {'schema': 'strategic-observatory/v1', 'observed_at': STAMP, 'state': 'PARTIAL',
            'metrics': [{'id': 'coverage', 'title': '结构覆盖', 'category': 'diagnostic',
                         'dimension': 'trust', 'current': value, 'target': 1.0,
                         'operator': 'gte', 'unit': 'ratio', 'metric_version': 'v1',
                         'verdict': 'OBSERVED' if value is not None else 'UNPROVABLE',
                         'missing_reason': 'no source' if value is None else None}],
            'trace': {'gaps': [{'id': 'gap', 'title': '未关联', 'next_action': '审阅映射'}]},
            'records': {'issues': []}, 'proposals': [{'candidate_key': 'mapping', 'title': '审阅映射',
                'status': 'review_candidate', 'formal_bet_id': None}],
            'source_states': [{'id': 'test', 'path': '/allowed/source.yaml', 'status': 'OBSERVED',
                               'sha256': 'a' * 64, 'observed_at': STAMP}],
            'phase_plans': [{'id': 'G1', 'title': '环境恢复', 'exit': ['cold gate pass'],
                              'depends_on': ['G0']}], 'private_prompt': 'DO_NOT_EXPORT'}


class ReportsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if MODULE.exists():
            spec = importlib.util.spec_from_file_location('strategy_reports', MODULE)
            cls.mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.mod)

    def setUp(self):
        self.assertTrue(MODULE.exists(), 'Reports module not implemented')

    def test_hourly_replacement_is_not_an_extra_observation_week(self):
        history = self.mod.update_history([], fixture(), STAMP)
        history = self.mod.update_history(history, fixture(.2), '2026-09-08T03:05:00Z')
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]['metrics']['coverage']['current'], .2)
        report = self.mod.publish_reports(fixture(.2), history, '2026-09-08T03:05:00Z')
        self.assertEqual(report['current']['weekly']['coverage']['observed_days'], 1)
        self.assertFalse(report['current']['weekly']['coverage']['value_window_proven'])

    def test_out_of_order_sample_does_not_replace_newer(self):
        history = self.mod.update_history([], fixture(.5), '2026-09-08T03:05:00Z')
        history = self.mod.update_history(history, fixture(.1), STAMP)
        self.assertEqual(history[0]['metrics']['coverage']['current'], .5)

    def test_unknown_is_null_and_no_fake_delta(self):
        history = self.mod.update_history([], fixture(None), STAMP)
        history = self.mod.update_history(history, fixture(.2), '2026-09-08T04:00:00Z')
        report = self.mod.publish_reports(fixture(.2), history, '2026-09-08T04:00:00Z')
        self.assertIsNone(history[0]['metrics']['coverage']['current'])
        self.assertEqual(report['current']['daily']['changes'], [])

    def test_unmeasured_internal_zero_not_a_numeric_observation(self):
        data = fixture(0)
        data['metrics'][0]['verdict'] = 'UNMEASURED'
        point = self.mod.update_history([], data, STAMP)[0]
        self.assertIsNone(point['metrics']['coverage']['current'])

    def test_metric_definition_change_breaks_comparison(self):
        history = self.mod.update_history([], fixture(.1), STAMP)
        changed = fixture(.7)
        changed['metrics'][0]['target'] = .8
        history = self.mod.update_history(history, changed, '2026-09-08T04:00:00Z')
        report = self.mod.publish_reports(changed, history, '2026-09-08T04:00:00Z')
        self.assertEqual(report['current']['daily']['changes'], [])

    def test_real_comparable_delta_retained(self):
        history = self.mod.update_history([], fixture(.1), STAMP)
        history = self.mod.update_history(history, fixture(.3), '2026-09-08T04:00:00Z')
        report = self.mod.publish_reports(fixture(.3), history, '2026-09-08T04:00:00Z')
        self.assertAlmostEqual(report['current']['daily']['changes'][0]['delta'], .2)

    def test_local_day_boundary_and_unique_day_coverage(self):
        history = self.mod.update_history([], fixture(), '2026-09-07T15:59:00Z')
        history = self.mod.update_history(history, fixture(), '2026-09-07T16:01:00Z')
        self.assertEqual([p['day'] for p in history], ['2026-09-07', '2026-09-08'])
        report = self.mod.publish_reports(fixture(), history, '2026-09-07T16:01:00Z')
        self.assertEqual(report['current']['weekly']['coverage']['observed_days'], 2)

    def test_history_is_bounded(self):
        history = []
        for hour in range(5):
            history = self.mod.update_history(history, fixture(), f'2026-09-08T0{hour}:00:00Z', max_points=3)
        self.assertEqual(len(history), 3)

    def test_empty_history_not_a_full_window(self):
        report = self.mod.publish_reports(fixture(None), [], STAMP)
        self.assertEqual(report['current']['weekly']['coverage']['observed_days'], 0)
        self.assertEqual(report['current']['weekly']['coverage']['expected_days'], 7)
        self.assertFalse(report['current']['weekly']['coverage']['complete_period'])

    def test_phase_report_is_preview_not_exit_acceptance(self):
        report = self.mod.publish_reports(fixture(), [], STAMP)['current']['phases'][0]
        self.assertEqual(report['phase_id'], 'G1')
        self.assertEqual(report['verdict'], 'NOT_PROVEN')
        self.assertIn('审阅', report['markdown'])

    def test_previous_week_is_archived_without_current_findings(self):
        history = self.mod.update_history([], fixture(), '2026-08-31T03:00:00Z')
        history = self.mod.update_history(history, fixture(.2), STAMP)
        report = self.mod.publish_reports(fixture(.2), history, STAMP)
        old = [r for r in report['archive'] if r['kind'] == 'weekly']
        self.assertEqual(len(old), 1)
        self.assertEqual(old[0]['blockers'], [])
        self.assertEqual(old[0]['proposal_keys'], [])

    def test_inputs_not_mutated_and_private_fields_excluded(self):
        data = fixture()
        before = copy.deepcopy(data)
        history = self.mod.update_history([], data, STAMP)
        report = self.mod.publish_reports(data, history, STAMP)
        self.assertEqual(data, before)
        self.assertNotIn('DO_NOT_EXPORT', json.dumps([history, report]))
        self.assertIn('mapping', report['current']['daily']['proposal_keys'])
        self.assertIn('正式 BET', report['current']['daily']['markdown'])

    def test_non_finite_and_bool_are_not_numeric_measurements(self):
        for value in [float('nan'), float('inf'), True]:
            with self.subTest(value=value):
                history = self.mod.update_history([], fixture(value), STAMP)
                self.assertIsNone(history[0]['metrics']['coverage']['current'])

    def test_partial_digest_scope_is_preserved(self):
        data=fixture();data['source_states'][0].update(sha256_scope='prefix_only',partial=True)
        report=self.mod.publish_reports(data,[],STAMP)['current']['daily']
        self.assertEqual(report['source_refs'][0]['sha256_scope'],'prefix_only')
        self.assertTrue(report['source_refs'][0]['partial'])
        self.assertIn('prefix_only',report['markdown'])
        self.assertIn('非全文件',report['markdown'])

    def test_frontmatter_hash_scope_survives_history_and_report(self):
        data = fixture()
        data['source_states'][0]['hash_scope'] = 'prefix:123'
        history = self.mod.update_history([], data, STAMP)
        self.assertEqual(history[0]['source_refs'][0]['hash_scope'], 'prefix:123')
        report = self.mod.publish_reports(data, history, STAMP)['current']['daily']
        self.assertEqual(report['source_refs'][0]['hash_scope'], 'prefix:123')
        self.assertIn('prefix:123', report['markdown'])
        self.assertIn('非全文件', report['markdown'])
        unknown = self.mod.publish_reports(fixture(), [], STAMP)['current']['daily']
        self.assertIn('范围未声明', unknown['markdown'])

    def test_corrupt_history_timestamp_is_rejected_not_dropped(self):
        point = self.mod.update_history([], fixture(), STAMP)[0]
        point['observed_at'] = 'PRIVATE malformed timestamp'
        with self.assertRaises(ValueError):
            self.mod.update_history([point], fixture(.2), '2026-09-08T04:00:00Z')

    def test_corrupt_history_metric_mapping_and_period_identity_are_rejected(self):
        point = self.mod.update_history([], fixture(), STAMP)[0]
        for field, value in [('metrics', []), ('bucket', '2026-09-08T12:00+0800'),
                             ('day', '2026-09-07'), ('week', '2026-W01')]:
            with self.subTest(field=field):
                malformed = copy.deepcopy(point)
                malformed[field] = value
                with self.assertRaises(ValueError):
                    self.mod.update_history([malformed], fixture(.2), '2026-09-08T04:00:00Z')

    def test_corrupt_history_metric_entry_is_rejected_before_change_processing(self):
        point = self.mod.update_history([], fixture(), STAMP)[0]
        point['metrics']['coverage'] = ['PRIVATE metric body']
        with self.assertRaises(ValueError):
            self.mod.update_history([point], fixture(.2), '2026-09-08T04:00:00Z')


if __name__ == '__main__':
    unittest.main(verbosity=2)
