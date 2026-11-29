import json
import unittest
from pathlib import Path
from search import LessonSearch

class SearchTests(unittest.TestCase):
    def setUp(self):
        self.engine = LessonSearch(json.loads((Path(__file__).parent / 'data/lessons.json').read_text()))

    def test_expected_source_first(self):
        self.assertEqual(self.engine.search('HTTP 409 capacity')[0]['citation'], 'lesson:api-validation')

    def test_unknown_and_blank_queries_abstain(self):
        for query in ['astronomy zebras', '', '???']:
            self.assertEqual(self.engine.search(query), [])

    def test_empty_corpora_rejected(self):
        for corpus in [[], iter([]), [{'id':'x','title':'','text':''}]]:
            with self.assertRaises(ValueError):
                LessonSearch(corpus)

    def test_single_document_is_retrievable(self):
        engine = LessonSearch([{'id':'one','title':'Python','text':'Python exceptions'}])
        self.assertEqual(engine.search('python')[0]['id'], 'one')

    def test_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            LessonSearch([{'id':'x','title':'a','text':'b'}] * 2)

    def test_invalid_limits(self):
        for limit in [0, -1, 1.5, True]:
            with self.assertRaises(ValueError):
                self.engine.search('python', limit)

if __name__ == '__main__':
    unittest.main()
