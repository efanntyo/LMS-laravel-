"""Original synthetic real-HTTP query-decoding regression controls."""
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen
from service import create_server


class QueryEncodingTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        owner = self
        class Engine:
            def search(self, query, limit):
                owner.calls.append((query, limit))
                return [{'query': query, 'limit': limit}]
        self.server = create_server(Engine())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f'http://127.0.0.1:{self.server.server_port}'

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self.assertFalse(self.thread.is_alive())

    def request(self, path):
        try:
            response = urlopen(self.base + path, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read()
            self.assertEqual(int(response.headers['Content-Length']), len(raw))
            self.assertIn('application/json', response.headers['Content-Type'])
            return response.status, json.loads(raw)

    def test_invalid_utf8_values_are_rejected_before_retrieval(self):
        for value in ['%FF', '%C3', '%C0%AF', '%ED%A0%80', 'valid%FFsuffix']:
            with self.subTest(value=value):
                self.assertEqual(self.request('/search?query='+value),
                                 (400, {'error': 'Invalid query encoding'}))
                self.assertEqual(self.calls, [])
        self.assertEqual(self.request('/health')[0], 200)
        self.assertEqual(self.request('/search?query=valid')[0], 200)
        self.assertEqual(self.calls, [('valid', 3)])

    def test_invalid_utf8_keys_and_limits_have_generic_rejection(self):
        for target in ['/search?%FF=x', '/search?query=x&limit=%FF',
                       '/search?query=x&other=%C3', '/search?query=x&query=%FF']:
            with self.subTest(target=target):
                self.assertEqual(self.request(target),
                                 (400, {'error': 'Invalid query encoding'}))
                self.assertEqual(self.calls, [])

    def test_valid_unicode_and_url_decoding_boundaries_are_preserved(self):
        for query in ['日本語 😀 �', 'café + & ?', '', '%FF', 'a+b c']:
            with self.subTest(query=query):
                self.assertEqual(self.request('/search?'+urlencode({'query':query,'limit':2})),
                                 (200, {'results':[{'query':query,'limit':2}], 'abstained':False}))
        # This increment validates decoded UTF-8 bytes, not percent-escape spelling.
        self.assertEqual(self.request('/search?query=%ZZ')[0], 200)
        self.assertEqual(self.calls[-1], ('%ZZ', 3))
        self.assertEqual(self.request('/search?query='+'a'*1000)[0],200)
        before=list(self.calls)
        self.assertEqual(self.request('/search?query='+'a'*1001)[0],400)
        self.assertEqual(self.calls,before)


if __name__ == '__main__':
    unittest.main()
