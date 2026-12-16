"""Real loopback fixture server tests; never contacts the production endpoint."""
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.parse import urlencode

import live_server
from test_observatory_query import fixture, STAMP


class ObserverHTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.page = self.root / 'page.html'; self.page.write_text('<h1>Fixture</h1>')
        self.doc = self.root / 'guide.md'; self.doc.write_text('first line\nsecond line\nthird line\n')
        self.sha = hashlib.sha256(self.doc.read_bytes()).hexdigest()
        self.snapshot = self.root / 'current.json'
        data = fixture()
        data['documents'] = [{'document_id': 'guide', 'path': str(self.doc), 'sha256': self.sha}]
        data['strategic']['documents'] = [{'id': 'guide', 'title': 'Guide', 'path': str(self.doc),
            'sha256': self.sha, 'observed_at': STAMP, 'observation_scope': 'content_hash_and_heading_index'}]
        self.snapshot.write_text(json.dumps(data))
        self.server = live_server.make_server(0, self.page, sources={}, snapshot_path=self.snapshot, document_root=self.root)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=3)
        self.tmp.cleanup()

    def get(self, target, method='GET', headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=3)
        try:
            connection.request(method, target, headers=headers or {})
            response = connection.getresponse()
            raw = response.read()
            return response.status, dict(response.getheaders()), raw
        finally:
            connection.close()

    def test_discovery_summary_entity_neighbors_brief_and_controls_are_real_gets(self):
        operations = [('manifest', {}), ('summary', {}), ('search', {'q': 'BET-TEST-1'}),
                      ('entity', {'id': 'bet:BET-TEST-1'}), ('neighbors', {'id': 'bet:BET-TEST-1'}),
                      ('brief', {'id': 'bet:BET-TEST-1', 'budget_bytes': '4096'}), ('controls', {})]
        for name, params in operations:
            with self.subTest(operation=name):
                status, headers, raw = self.get('/api/v1/' + name + ('?' + urlencode(params) if params else ''))
                self.assertEqual(status, 200, raw)
                payload = json.loads(raw)
                self.assertTrue(payload['read_only'])
                self.assertEqual(payload['generation_id'], 'generation-1')
                self.assertEqual(headers.get('X-Content-Type-Options'), 'nosniff')
                self.assertNotIn(b'PRIVATE_SENTINEL', raw)

    def test_generation_and_duplicate_query_values_are_rejected(self):
        for target, expected in [('/api/v1/summary?generation=old', 409),
                                 ('/api/v1/search?q=a&q=b', 400),
                                 ('/api/v1/search?path=/etc/passwd', 400),
                                 ('/api/v1/search?limit=1000000', 400)]:
            self.assertEqual(self.get(target)[0], expected, target)

    def test_actual_wire_bytes_match_the_brief_budget(self):
        data = json.loads(self.snapshot.read_text())
        node = data['strategic']['trace']['nodes'][1]
        node['title'] = 'x' * 1500; node['facts'] = {}
        self.snapshot.write_text(json.dumps(data))
        status, headers, raw = self.get('/api/v1/brief?' + urlencode({
            'id': node['id'], 'budget_bytes': '4096'}))
        self.assertEqual(status, 200, raw)
        self.assertLessEqual(len(raw), 4096)
        self.assertEqual(int(headers['Content-Length']), len(raw))
        self.assertEqual(json.loads(raw)['data']['budget']['used_bytes'], len(raw))

    def test_pinned_document_requires_generation_and_full_digest(self):
        for params in ({'id': 'guide'}, {'id': 'guide', 'generation': 'generation-1'},
                       {'id': 'guide', 'expected_sha256': self.sha},
                       {'id': 'guide', 'generation': 'generation-1', 'expected_sha256': self.sha, 'hash_scope': 'prefix:123'}):
            self.assertEqual(self.get('/api/v1/document?' + urlencode(params))[0], 400)

    def test_pinned_document_reads_exact_lines_and_rejects_drift_without_body(self):
        params = {'id': 'guide', 'generation': 'generation-1', 'expected_sha256': self.sha,
                  'start_line': '2', 'max_lines': '1'}
        status, _, raw = self.get('/api/v1/document?' + urlencode(params))
        self.assertEqual(status, 200, raw)
        result = json.loads(raw)
        self.assertEqual(result['data']['text'], 'second line\n')
        self.assertEqual(result['data']['source']['sha256'], self.sha)
        self.assertEqual(result['data']['source']['hash_scope'], 'full_file')
        self.doc.write_text('private changed body\n')
        status, _, raw = self.get('/api/v1/document?' + urlencode(params))
        self.assertEqual(status, 409)
        self.assertNotIn(b'private changed body', raw)

    def test_pinned_document_rejects_symlink_and_wrong_generation(self):
        params = {'id': 'guide', 'generation': 'old', 'expected_sha256': self.sha}
        self.assertEqual(self.get('/api/v1/document?' + urlencode(params))[0], 409)
        params['generation'] = 'generation-1'
        target = self.root / 'secret.md'; target.write_text('PRIVATE_SENTINEL')
        self.doc.unlink(); self.doc.symlink_to(target)
        status, _, raw = self.get('/api/v1/document?' + urlencode(params))
        self.assertEqual(status, 403)
        self.assertNotIn(b'PRIVATE_SENTINEL', raw)

    def test_cross_site_and_all_write_methods_stay_denied(self):
        status, _, _ = self.get('/api/v1/manifest', headers={'Origin': 'https://elsewhere.test'})
        self.assertEqual(status, 403)
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            self.assertEqual(self.get('/api/v1/controls', method=method)[0], 405)

    def test_old_document_endpoint_is_explicitly_unpinned_compatible_text(self):
        status, headers, body = self.get('/document?id=guide')
        self.assertEqual(status, 200)
        self.assertEqual(body, self.doc.read_bytes())
        self.assertEqual(headers.get('X-Observer-Read-Mode'), 'legacy-unpinned')


if __name__ == '__main__':
    unittest.main(verbosity=2)
