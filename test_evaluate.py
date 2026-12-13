import copy
import unittest
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from evaluate import evaluate


class FixedSearch:
    """Hand-ranked results isolate metric correctness from the BM25 implementation."""
    lessons = [{'id': key} for key in ['a', 'b', 'c']]

    def search(self, query, limit=3):
        return [{'id': key} for key in {'multi': ['c', 'a', 'b'], 'miss': [],
                                       'unknown': [], 'false-positive': ['c']}[query]][:limit]


def dataset(cases):
    return {'schema_version': 1, 'dataset_id': 'test', 'cases': [
        {'id': str(i), 'query': query, 'relevant_ids': labels}
        for i, (query, labels) in enumerate(cases)]}


class EvaluationTests(unittest.TestCase):
    def test_macro_recall_and_separate_unknown_denominator(self):
        report = evaluate(FixedSearch(), dataset([
            ('multi', ['a', 'b']), ('miss', ['a']),
            ('unknown', []), ('false-positive', [])]), (1, 2, 3))
        self.assertEqual(report['macro_recall_at_k'], {'1': 0, '2': .25, '3': .5})
        self.assertEqual(report['unknown_abstention_rate'], .5)
        self.assertIsNone(report['cases'][2]['recall_at_k'])

    def test_absent_groups_use_null_not_perfect_score(self):
        self.assertIsNone(evaluate(FixedSearch(), dataset([('unknown', [])]))['macro_recall_at_k']['1'])
        self.assertIsNone(evaluate(FixedSearch(), dataset([('miss', ['a'])]))['unknown_abstention_rate'])

    def test_precision_uses_requested_k_including_unfilled_positions(self):
        report = evaluate(FixedSearch(), dataset([
            ('multi', ['a', 'b']), ('miss', ['a']),
            ('unknown', []), ('false-positive', [])]), (1, 2, 3, 4))
        self.assertEqual(report['macro_precision_at_k'],
                         {'1': 0, '2': .25, '3': 1 / 3, '4': .25})
        self.assertEqual(report['cases'][0]['precision_at_k']['4'], .5)
        self.assertIsNone(report['cases'][3]['precision_at_k'])

    def test_reciprocal_rank_stops_at_first_relevant_and_cutoff(self):
        report = evaluate(FixedSearch(), dataset([
            ('multi', ['a', 'b']), ('miss', ['a']), ('false-positive', [])]), (1, 2, 3))
        self.assertEqual(report['cases'][0]['reciprocal_rank_at_k'],
                         {'1': 0.0, '2': .5, '3': .5})
        self.assertEqual(report['mean_reciprocal_rank_at_k'], {'1': 0, '2': .25, '3': .25})
        self.assertIsNone(report['cases'][2]['reciprocal_rank_at_k'])

    def test_new_metrics_absent_answerable_group_and_unsorted_cutoffs(self):
        report = evaluate(FixedSearch(), dataset([('unknown', [])]), (3, 1))
        self.assertEqual(report['macro_precision_at_k'], {'3': None, '1': None})
        self.assertEqual(report['mean_reciprocal_rank_at_k'], {'3': None, '1': None})
        report = evaluate(FixedSearch(), dataset([('multi', ['a', 'b'])]), (3, 1))
        self.assertEqual(report['macro_precision_at_k'], {'3': 2 / 3, '1': 0})
        self.assertEqual(report['mean_reciprocal_rank_at_k'], {'3': .5, '1': 0})

    def test_invalid_labels_ids_queries_and_schema_rejected(self):
        original = dataset([('multi', ['a'])])
        for field, value in [('relevant_ids', ['missing']), ('relevant_ids', ['a', 'a']),
                             ('relevant_ids', 'a'), ('query', None), ('id', '')]:
            with self.subTest(field=field, value=value):
                bad = copy.deepcopy(original)
                bad['cases'][0][field] = value
                with self.assertRaises(ValueError):
                    evaluate(FixedSearch(), bad)
        for bad in [dict(original, schema_version=2), dict(original, cases=[]),
                    dict(original, cases=original['cases'] * 2)]:
            with self.assertRaises(ValueError):
                evaluate(FixedSearch(), bad)

    def test_dataset_object_schema_type_and_identity_rejected(self):
        original = dataset([('multi', ['a'])])
        invalid = [None, [], 'dataset', 1, True,
                   dict(original, schema_version=True), dict(original, schema_version=1.0),
                   dict(original, schema_version='1')]
        for value in [None, '', '   ', 0, True, [], {}]:
            invalid.append(dict(original, dataset_id=value))
        missing = copy.deepcopy(original); del missing['dataset_id']; invalid.append(missing)
        for bad in invalid:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluate(FixedSearch(), bad)

    def test_cases_must_be_nonempty_list_of_objects(self):
        original = dataset([('multi', ['a'])])
        for cases in [None, [], {}, 'cases', 1, True, (original['cases'][0],),
                      [None], [[]], [42], ['case']]:
            with self.subTest(cases=cases), self.assertRaises(ValueError):
                evaluate(FixedSearch(), dict(original, cases=cases))

    def test_all_metadata_and_late_cases_fail_before_search(self):
        class Spy(FixedSearch):
            def search(self, query, limit=3):
                raise AssertionError('search must not run for malformed datasets')
        original = dataset([('multi', ['a'])])
        for bad in [dict(original, dataset_id=None),
                    dict(original, cases=original['cases'] + [42]),
                    dict(original, cases=original['cases'] + [{'id': 'later', 'query': 'x', 'relevant_ids': ['missing']}])]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                evaluate(Spy(), bad)
        # A valid metadata string is retained, not silently normalized.
        valid = evaluate(FixedSearch(), dict(original, dataset_id='  valid  '))
        self.assertEqual(valid['dataset_id'], '  valid  ')

    def test_real_cli_invalid_datasets_have_nonzero_exit_and_no_report(self):
        root = Path(__file__).resolve().parent
        base = json.loads((root / 'data/evaluation.json').read_text())
        missing = copy.deepcopy(base); del missing['dataset_id']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'invalid.json'
            for bad in [[], dict(base, schema_version=True), dict(base, schema_version=1.0), missing,
                        dict(base, cases=[None])]:
                with self.subTest(bad=bad):
                    path.write_text(json.dumps(bad))
                    result = subprocess.run([sys.executable, str(root / 'evaluate.py'), '--dataset', str(path)],
                                            cwd=directory, text=True, capture_output=True, timeout=30)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(result.stdout, '')
                    self.assertIn('ValueError', result.stderr)

    def test_invalid_cutoffs_rejected(self):
        for ks in [(), (True,), (0,), (1, 1), (1.5,)]:
            with self.assertRaises(ValueError):
                evaluate(FixedSearch(), dataset([('multi', ['a'])]), ks)


if __name__ == '__main__':
    unittest.main()
