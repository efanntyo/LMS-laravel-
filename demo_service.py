"""Start an isolated real HTTP service, verify evidence, and stop it."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def request(base, path, expected_status=200, method='GET'):
    try:
        response = urlopen(Request(base + path, method=method), timeout=5)
    except HTTPError as error:
        response = error
    with response:
        if response.status != expected_status:
            raise AssertionError(f'Expected HTTP {expected_status}, got {response.status}')
        return json.load(response), response.headers


def main():
    # Run from a different directory to exercise corpus-path independence.
    with tempfile.TemporaryDirectory() as directory:
        process = subprocess.Popen([sys.executable, '-u', str(ROOT / 'service.py'), '--port', '0'],
                                   cwd=directory, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        try:
            # Bound startup; kill the owned child before waiting for reader shutdown.
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                base = pool.submit(process.stdout.readline)
                try:
                    base = base.result(timeout=10).strip()
                except TimeoutError:
                    process.kill()
                    raise RuntimeError('Service startup timed out') from None
            if not base.startswith('http://127.0.0.1:'):
                raise RuntimeError('Service did not report a localhost URL')
            health, _ = request(base, '/health')
            if health != {'status': 'ok', 'mode': 'synthetic-retrieval'}:
                raise AssertionError('Unexpected service health payload')
            cases = []
            for query, expected in [('HTTP 409 capacity', 'api-validation'), ('astronomy zebras', None)]:
                result, _ = request(base, '/search?' + urlencode({'query': query, 'limit': 1}))
                ids = [item['id'] for item in result['results']]
                if ids != ([expected] if expected else []) or result['abstained'] != (expected is None):
                    raise AssertionError('HTTP evidence differs from expected synthetic sources')
                if expected and result['results'][0]['citation'] != 'lesson:' + expected:
                    raise AssertionError('Missing source citation')
                cases.append({'query': query, 'ids': ids, 'abstained': result['abstained']})
            rejected = []
            for path, status, expected, method in [
                ('/search?query=x&limit=0', 400,
                 {'error': 'Query must be at most 1000 characters; limit must be 1 to 10'}, 'GET'),
                ('/missing', 404, {'error': 'Route not found'}, 'GET'),
                ('/search', 405, {'error': 'Use GET'}, 'POST'),
            ]:
                payload, headers = request(base, path, status, method)
                if payload != expected or (status == 405 and headers.get('Allow') != 'GET'):
                    raise AssertionError('Unexpected HTTP rejection contract')
                rejected.append({'path': path, 'method': method, 'status': status, 'error': payload['error']})
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            process.stdout.close()
            process.stderr.close()
    print(json.dumps({'checks_passed': True, 'synthetic': True, 'cases': cases,
                      'health_checked': True, 'rejections': rejected,
                      'service_stopped': process.returncode is not None}, indent=2))


if __name__ == '__main__':
    main()
