from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from search import LessonSearch


class CorpusValidationTests(unittest.TestCase):
    def test_real_service_rejects_invalid_corpus_before_listening(self):
        root = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.json'
            for lesson in ({'id': 7, 'title': 'Python', 'text': 'Python exceptions'},
                           {'id': 'one', 'title': None, 'text': 'Python exceptions'}):
                text = json.dumps([lesson])
                path.write_text(text)
                result = subprocess.run([sys.executable, str(root / 'service.py'), '--port', '0',
                                         '--corpus', str(path)], cwd=directory,
                                        capture_output=True, text=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, '')
                self.assertIn('ValueError:', result.stderr)
                self.assertEqual(path.read_text(), text)
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_invalid_records_fail_before_index_creation_without_mutating_input(self):
        good = {'id': 'one', 'title': 'Python', 'text': 'Python exceptions'}
        cases = [None, 1, True, 'lesson', [], {},
                 {'title': 'Python', 'text': 'Python exceptions'}]
        for field in ('id', 'title', 'text'):
            for value in (None, 1, True, [], {}):
                cases.append({**good, field: value})
            bad = dict(good)
            del bad[field]
            cases.append(bad)
        cases += [{**good, 'id': ''}, {**good, 'id': ' \t\n'}]
        for record in cases:
            corpus = [deepcopy(good), record]
            before = deepcopy(corpus)
            with self.subTest(record=record), patch('search.BM25Okapi') as index:
                with self.assertRaises(ValueError):
                    LessonSearch(corpus)
                index.assert_not_called()
                self.assertEqual(corpus, before)

    def test_noniterable_and_scalar_containers_are_rejected_as_corpus_errors(self):
        for corpus in (None, 1, True, 'lesson', b'lesson', {'id': 'one'}):
            with self.subTest(corpus=corpus), patch('search.BM25Okapi') as index:
                with self.assertRaises(ValueError):
                    LessonSearch(corpus)
                index.assert_not_called()

    def test_valid_iterables_unicode_ids_and_extra_metadata_remain_detached(self):
        rows = [{'id': 'pelajaran-α', 'title': 'Python', 'text': 'Python exceptions',
                 'metadata': {'tags': ['synthetic'], 'optional': None}},
                {'id': 'second', 'title': '', 'text': 'Booking capacity'}]
        original = deepcopy(rows)
        engine = LessonSearch(iter(rows))
        rows[0]['id'] = 'changed'
        rows[0]['metadata']['tags'].append('changed')
        result = engine.search('python')
        self.assertEqual(result[0]['id'], 'pelajaran-α')
        self.assertEqual(result[0]['citation'], 'lesson:pelajaran-α')
        self.assertEqual(engine.lessons, original)
        result[0]['metadata']['tags'].append('result-change')
        self.assertEqual(engine.lessons, original)
        self.assertEqual(engine.search('capacity')[0]['id'], 'second')


if __name__ == '__main__':
    unittest.main()
