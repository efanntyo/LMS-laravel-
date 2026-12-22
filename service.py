"""Read-only localhost HTTP adapter for the synthetic lesson retriever."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from search import LessonSearch

ROOT = Path(__file__).resolve().parent


def create_server(engine, port=0):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Do not write queries or headers to an access log.

        def respond(self, status, payload, headers=None):
            raw = json.dumps(payload, allow_nan=False).encode('utf-8')
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            for key, value in (headers or {}).items():
                self.send_header(key, value)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            try:
                url = urlsplit(self.path)
            except ValueError:
                return self.respond(400, {'error': 'Invalid request target'})
            if url.path == '/health':
                return self.respond(200, {'status': 'ok', 'mode': 'synthetic-retrieval'})
            if url.path != '/search':
                return self.respond(404, {'error': 'Route not found'})
            try:
                params = parse_qs(url.query, keep_blank_values=True, errors='strict')
            except UnicodeDecodeError:
                return self.respond(400, {'error': 'Invalid query encoding'})
            if (set(params) - {'query', 'limit'} or len(params.get('query', [])) != 1
                    or len(params.get('limit', ['3'])) != 1):
                return self.respond(400, {'error': 'Provide one query and at most one limit'})
            query, limit = params['query'][0], params.get('limit', ['3'])[0]
            if len(query) > 1000 or limit not in {str(n) for n in range(1, 11)}:
                return self.respond(400, {'error': 'Query must be at most 1000 characters; limit must be 1 to 10'})
            try:
                results = engine.search(query, limit=int(limit))
                self.respond(200, {'results': results, 'abstained': not results})
            except Exception:
                self.respond(500, {'error': 'Retrieval failed'})

        def do_POST(self):
            self.respond(405, {'error': 'Use GET'}, {'Allow': 'GET'})

    return ThreadingHTTPServer(('127.0.0.1', port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    parser.add_argument('--corpus', type=Path, default=ROOT / 'data/lessons.json')
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error('port must be between 0 and 65535')
    engine = LessonSearch(json.loads(args.corpus.read_text(encoding='utf-8')))
    with create_server(engine, args.port) as server:
        print(f'http://127.0.0.1:{server.server_port}', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
