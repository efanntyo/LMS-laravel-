import json
import socket
import threading
import unittest
from service import create_server


class SearchSpy:
    def __init__(self): self.calls = []
    def search(self, query, limit):
        self.calls.append((query, limit))
        return [{'id': 'synthetic', 'query': query}]


class RequestTargetTests(unittest.TestCase):
    def setUp(self):
        self.engine = SearchSpy()
        self.server = create_server(self.engine)
        self.errors = []
        # Capture server worker errors instead of printing baseline tracebacks.
        self.server.handle_error = lambda request, address: self.errors.append('worker error')
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown(); self.server.server_close(); self.thread.join(timeout=5)

    def raw_get(self, target):
        with socket.create_connection(self.server.server_address, timeout=5) as connection:
            connection.sendall(f'GET {target} HTTP/1.0\r\nHost: localhost\r\n\r\n'.encode('ascii'))
            chunks = []
            while chunk := connection.recv(8192): chunks.append(chunk)
        raw = b''.join(chunks)
        parts = raw.split(b'\r\n\r\n', 1)
        self.assertEqual(len(parts), 2, 'server must send an HTTP response rather than disconnect')
        head, body = parts
        lines = head.decode('ascii').split('\r\n')
        headers = dict(line.split(': ', 1) for line in lines[1:])
        self.assertIn('application/json', headers['Content-Type'])
        self.assertEqual(int(headers['Content-Length']), len(body))
        return int(lines[0].split()[1]), json.loads(body)

    def test_malformed_absolute_targets_return_generic_json_before_search(self):
        for target in ['http://[::1/search?query=synthetic-private-marker',
                       'http://[broken/search?query=x']:
            with self.subTest(target=target):
                self.assertEqual(self.raw_get(target), (400, {'error': 'Invalid request target'}))
                self.assertEqual(self.raw_get('/health')[0], 200)
        self.assertEqual(self.engine.calls, [])
        self.assertEqual(self.errors, [])

    def test_valid_absolute_form_and_brackets_inside_query_are_preserved(self):
        for target, query in [('http://localhost/search?query=python', 'python'),
                              ('/search?query=literal[bracket]', 'literal[bracket]'),
                              ('/search?query=literal%20%5Bbracket%5D', 'literal [bracket]')]:
            with self.subTest(target=target):
                status, data = self.raw_get(target)
                self.assertEqual(status, 200)
                self.assertEqual(data['results'][0]['query'], query)
                self.assertFalse(data['abstained'])
        self.assertEqual(self.engine.calls, [('python', 3), ('literal[bracket]', 3), ('literal [bracket]', 3)])
        self.assertEqual(self.errors, [])


if __name__ == '__main__': unittest.main()
