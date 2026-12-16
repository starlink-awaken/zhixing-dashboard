import unittest
from swarm_telemetry import SwarmTelemetry

class TestSwarmTelemetry(unittest.TestCase):
    def setUp(self):
        self.tel = SwarmTelemetry()

    def test_get_topology(self):
        topo = self.tel.get_topology()
        self.assertIn('summary', topo)
        self.assertIn('nodes', topo)
        self.assertIn('links', topo)

        nodes = topo['nodes']
        node_ids = [n['id'] for n in nodes]
        self.assertIn('agent-xiamingxing', node_ids)
        self.assertIn('agent-antigravity', node_ids)
        self.assertIn('agent-aetherforge-copilot', node_ids)
        self.assertIn('agent-sentinel-autohealer', node_ids)

        links = topo['links']
        self.assertGreater(len(links), 5)
        self.assertEqual(topo['summary']['isolation_compliance'], '100% PASW')

if __name__ == '__main__':
    unittest.main()
