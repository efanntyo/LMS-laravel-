"""Original synthetic, portable real-service query-encoding walkthrough."""
import concurrent.futures
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent


def request(base, path, status=200):
    try:
        response = urlopen(base+path, timeout=5)
    except HTTPError as error:
        response = error
    with response:
        raw = response.read()
        if response.status != status:
            raise AssertionError(f'Expected HTTP {status}, got {response.status}')
        if (int(response.headers['Content-Length']) != len(raw) or
                response.headers.get_content_type() != 'application/json'):
            raise AssertionError('Unexpected JSON framing')
        return json.loads(raw)


def main():
    with tempfile.TemporaryDirectory(prefix='lms-query-demo-') as directory:
        process = subprocess.Popen([sys.executable,'-u',str(ROOT/'service.py'),'--port','0'],
            cwd=directory,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                pending = pool.submit(process.stdout.readline)
                try:
                    base = pending.result(timeout=10).strip()
                except TimeoutError:
                    process.kill()
                    raise RuntimeError('Service startup timed out') from None
            if not base.startswith('http://127.0.0.1:'):
                raise RuntimeError('Service did not report a loopback URL')
            if request(base,'/health') != {'status':'ok','mode':'synthetic-retrieval'}:
                raise AssertionError('Unexpected health')
            rejected=[]
            for path in ['/search?query='+v for v in
                         ['%FF','%C3','%C0%AF','%ED%A0%80','valid%FFsuffix']] + [
                         '/search?%FF=x','/search?query=x&limit=%FF',
                         '/search?query=x&other=%C3','/search?query=x&query=%FF']:
                if request(base,path,400) != {'error':'Invalid query encoding'}:
                    raise AssertionError('Unexpected invalid-encoding response')
                rejected.append({'path':path,'status':400})
            accepted=[]
            for query, expected in [('HTTP 409 capacity','api-validation'),
                                    ('astronomy 日本語 😀 �',None),('%FF',None),('%ZZ',None),('',None)]:
                result=request(base,'/search?'+urlencode({'query':query,'limit':1}))
                ids=[item['id'] for item in result['results']]
                if (ids != ([expected] if expected else []) or
                        type(result['abstained']) is not bool or result['abstained'] != (expected is None)):
                    raise AssertionError('Unexpected retrieval evidence')
                if expected and result['results'][0]['citation'] != 'lesson:'+expected:
                    raise AssertionError('Unexpected citation')
                accepted.append({'query':query,'status':200,'ids':ids,'abstained':result['abstained']})
            if request(base,'/search?query='+'z'*1000) != {'results':[],'abstained':True}:
                raise AssertionError('Expected 1000-character query acceptance')
            if request(base,'/search?query='+'z'*1001,400) != {
                'error':'Query must be at most 1000 characters; limit must be 1 to 10'}:
                raise AssertionError('Expected 1001-character rejection')
            if request(base,'/health') != {'status':'ok','mode':'synthetic-retrieval'}:
                raise AssertionError('Health lost after controls')
        finally:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill();process.wait(timeout=5)
            process.stdout.close();process.stderr.close()
    if Path(directory).exists() or process.poll() is None:
        raise AssertionError('Owned resources remain')
    print(json.dumps({'synthetic':True,'checks_passed':True,'rejected':rejected,'accepted':accepted,
        'decoded_length_controls':{'1000':200,'1001':400},'health_checked_before_and_after':True,
        'service_stopped':True,'temporary_directory_removed':True},indent=2))


if __name__=='__main__':
    main()
