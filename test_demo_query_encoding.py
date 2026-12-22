"""Portable output and real-child false-success/cleanup controls."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import demo_query_encoding as demo


class QueryDemoTests(unittest.TestCase):
    def test_portable_complete_output_and_caller_preservation(self):
        with tempfile.TemporaryDirectory() as directory:
            marker=Path(directory)/'keep.txt';marker.write_text('caller bytes')
            run=subprocess.run([sys.executable,str(demo.ROOT/'demo_query_encoding.py')],
                cwd=directory,capture_output=True,text=True,timeout=30)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(run.stdout,(demo.ROOT/'examples/query-encoding-demo-output.json').read_text())
            self.assertEqual(marker.read_text(),'caller bytes')
            self.assertEqual([p.name for p in Path(directory).iterdir()],['keep.txt'])

    def check_failure(self, root, request=None):
        real_popen=subprocess.Popen;owned=[];directories=[]
        def start(*args,**kwargs):
            child=real_popen(*args,**kwargs);owned.append(child);directories.append(Path(kwargs['cwd']))
            return child
        stdout=io.StringIO()
        with patch.object(demo,'ROOT',root),patch.object(demo.subprocess,'Popen',side_effect=start), \
                patch.object(demo,'request',request or demo.request),contextlib.redirect_stdout(stdout):
            with self.assertRaises(AssertionError):demo.main()
        self.assertEqual(stdout.getvalue(),'')
        self.assertEqual(len(owned),1)
        self.assertIsNotNone(owned[0].poll())
        self.assertFalse(directories[0].exists())

    def test_permissive_runtime_cannot_print_success_and_child_is_stopped(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)/'copy'
            shutil.copytree(demo.ROOT,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
            path=root/'service.py';source=path.read_text()
            self.assertEqual(source.count(", errors='strict'"),1)
            path.write_text(source.replace(", errors='strict'",''))
            self.check_failure(root)

    def test_late_citation_failure_cleans_child_after_real_http_checks(self):
        real=demo.request
        def corrupt(base,path,*args):
            payload=real(base,path,*args)
            if path.startswith('/search?query=HTTP'):
                payload['results'][0]['citation']='lesson:wrong-synthetic-citation'
            return payload
        self.check_failure(demo.ROOT,corrupt)
