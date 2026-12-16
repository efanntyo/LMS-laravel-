import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from search import LessonSearch

ROOT=Path(__file__).resolve().parent


class SnapshotTests(unittest.TestCase):
    def test_constructor_detaches_nested_input_and_iterable_before_indexing(self):
        rows=[{'id':'original','title':'Alpha','text':'alpha source','metadata':{'tag':'synthetic'}}]
        engine=LessonSearch(iter(rows));expected=engine.search('alpha')
        rows[0].update(id='changed',title='Different',text='replacement')
        rows[0]['metadata']['tag']='changed';rows.clear()
        self.assertEqual(engine.search('alpha'),expected)
        self.assertEqual(engine.lessons[0]['id'],'original')

    def test_metadata_views_token_views_and_returned_results_do_not_mutate_index(self):
        engine=LessonSearch([{'id':'original','title':'Alpha','text':'alpha source','metadata':{'tag':'synthetic'}}])
        expected=engine.search('alpha')
        lessons=engine.lessons;lessons[0]['id']='changed';lessons[0]['metadata']['tag']='changed';lessons.clear()
        corpus=engine.corpus;corpus[0].clear();corpus.clear()
        self.assertEqual(engine.search('alpha'),expected)
        output=engine.search('alpha');output[0]['text']='changed';output[0]['metadata']['tag']='changed'
        self.assertEqual(engine.search('alpha'),expected)

    def test_real_portable_http_and_evaluation_walkthrough_matches_complete_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            run=subprocess.run([sys.executable,str(ROOT/'demo_snapshot.py')],cwd=directory,text=True,capture_output=True,timeout=20)
            self.assertEqual(run.returncode,0,run.stderr)
            self.assertEqual(run.stderr,'')
            self.assertEqual(run.stdout,(ROOT/'examples/snapshot-demo-output.json').read_text())


if __name__=='__main__':unittest.main()
