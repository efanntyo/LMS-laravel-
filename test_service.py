import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from service import create_server


class FakeSearch:
    def search(self, query, limit):
        if query == 'fail':
            raise RuntimeError('private implementation detail')
        return [] if not query else [{'id': 'example', 'citation': 'lesson:example', 'limit': limit, 'query': query}]


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.server = create_server(FakeSearch())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)

    def request(self, path, method='GET'):
        try:
            response = urlopen(Request(self.base + path, method=method), timeout=5)
        except HTTPError as error:
            response = error
        with response:
            data = response.read()
            self.assertEqual(int(response.headers['Content-Length']), len(data))
            self.assertIn('application/json', response.headers['Content-Type'])
            return response.status, json.loads(data), response.headers

    def test_query_limit_and_empty_input(self):
        for query in ['HTTP 409', '日本語 + & ?']:
            status, data, _ = self.request('/search?' + urlencode({'query': query, 'limit': 2}))
            self.assertEqual(status, 200)
            self.assertEqual(data['results'][0]['limit'], 2)
            self.assertEqual(data['results'][0]['query'], query)
            self.assertFalse(data['abstained'])
        self.assertEqual(self.request('/search?query=')[1], {'results': [], 'abstained': True})

    def test_invalid_contract_requests(self):
        for query in ['', 'query=x&query=y', 'query=x&limit=1&limit=2', 'query=x&other=y',
                      'query=x&limit=0', 'query=x&limit=11', 'query=x&limit=True',
                      'query=x&limit=1.5', 'query=x&limit=', 'query=' + 'x' * 1001]:
            with self.subTest(query=query[:80]):
                self.assertEqual(self.request('/search?' + query)[0], 400)

    def test_health_unknown_route_and_method(self):
        self.assertEqual(self.request('/health')[1]['status'], 'ok')
        self.assertEqual(self.request('/missing')[0], 404)
        status, _, headers = self.request('/search', 'POST')
        self.assertEqual(status, 405)
        self.assertEqual(headers['Allow'], 'GET')

    def test_search_failure_does_not_disclose_exception(self):
        status, data, _ = self.request('/search?query=fail')
        self.assertEqual((status, data), (500, {'error': 'Retrieval failed'}))


if __name__ == '__main__':
    unittest.main()
