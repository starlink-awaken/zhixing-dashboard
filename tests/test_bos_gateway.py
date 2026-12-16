import unittest
from bos_gateway import BOSGateway

class TestBOSGateway(unittest.TestCase):
    def setUp(self):
        self.gw = BOSGateway()

    def test_list_services(self):
        svcs = self.gw.list_services()
        self.assertGreater(len(svcs), 10)
        # Verify native services exist
        uris = [s['uri'] for s in svcs]
        self.assertIn('bos://governance/observatory/query', uris)
        self.assertIn('bos://governance/observatory/auto-heal', uris)
        self.assertIn('bos://compute/observatory/tokenomics', uris)
        self.assertIn('bos://swarm/observatory/topology', uris)

    def test_get_domains_summary(self):
        summary = self.gw.get_domains_summary()
        self.assertIn('total_services', summary)
        self.assertIn('domains', summary)
        self.assertIn('governance', summary['domains'])
        self.assertIn('compute', summary['domains'])

    def test_filter_by_domain(self):
        gov_svcs = self.gw.list_services(domain='governance')
        self.assertTrue(all(s['domain'] == 'governance' for s in gov_svcs))

    def test_resolve_and_invoke_probe(self):
        res = self.gw.resolve_and_invoke('bos://governance/observatory/proposals', payload={'action': 'list'})
        self.assertEqual(res['status'], 'success')
        self.assertEqual(res['target_type'], 'native_observatory_service')

if __name__ == '__main__':
    unittest.main()
