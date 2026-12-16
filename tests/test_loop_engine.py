#!/usr/bin/env python3
import unittest
import json
from pathlib import Path

from loop_engine import LoopEngine

class TestLoopEngine(unittest.TestCase):
    def setUp(self):
        self.engine = LoopEngine()

    def test_get_telemetry_structure(self):
        data = self.engine.get_telemetry()
        self.assertIn('overall_loop_health_pct', data)
        self.assertIn('loops', data)
        loops = data['loops']
        for loop_id in ('loop_strategic', 'loop_ooda', 'loop_knowledge', 'loop_breaker'):
            self.assertIn(loop_id, loops)
            q = loops[loop_id]['quintuple']
            self.assertIn('sensor', q)
            self.assertIn('controller', q)
            self.assertIn('actuator', q)
            self.assertIn('feedback', q)
            self.assertIn('brake', q)
            self.assertGreaterEqual(q['feedback']['closed_loop_efficiency_pct'], 0.0)

    def test_step_strategic_circuit(self):
        res = self.engine.step_circuit('loop_strategic')
        self.assertEqual(res['status'], 'success')
        self.assertIn('step_record', res)
        record = res['step_record']
        self.assertEqual(record['loop_id'], 'loop_strategic')
        self.assertEqual(len(record['trajectory']), 4)
        phases = [step['phase'] for step in record['trajectory']]
        self.assertEqual(phases, ['SENSOR', 'CONTROLLER', 'ACTUATOR', 'FEEDBACK'])

    def test_step_knowledge_circuit(self):
        res = self.engine.step_circuit('loop_knowledge')
        self.assertEqual(res['status'], 'success')
        self.assertIn('step_record', res)
        record = res['step_record']
        self.assertEqual(record['loop_id'], 'loop_knowledge')
        self.assertEqual(len(record['trajectory']), 4)

    def test_causal_dag(self):
        dag = self.engine.get_causal_dag()
        self.assertIn('nodes', dag)
        self.assertIn('links', dag)
        self.assertGreaterEqual(len(dag['nodes']), 5)
        self.assertGreaterEqual(len(dag['links']), 5)
        for link in dag['links']:
            self.assertIn(link['polarity'], ('positive', 'negative', 'delay'))
            self.assertIn(link['sign'], ('+', '-', '//'))

if __name__ == '__main__':
    unittest.main()
