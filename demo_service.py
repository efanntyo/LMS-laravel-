"""Start an isolated real HTTP service, verify evidence, and stop it."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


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
            cases = []
            for query, expected in [('HTTP 409 capacity', 'api-validation'), ('astronomy zebras', None)]:
                with urlopen(base + '/search?' + urlencode({'query': query, 'limit': 1}), timeout=5) as response:
                    result = json.load(response)
                ids = [item['id'] for item in result['results']]
                if ids != ([expected] if expected else []) or result['abstained'] != (expected is None):
                    raise AssertionError('HTTP evidence differs from expected synthetic sources')
                if expected and result['results'][0]['citation'] != 'lesson:' + expected:
                    raise AssertionError('Missing source citation')
                cases.append({'query': query, 'ids': ids, 'abstained': result['abstained']})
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
                      'service_stopped': process.returncode is not None}, indent=2))


if __name__ == '__main__':
    main()
