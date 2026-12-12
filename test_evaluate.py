import copy
import unittest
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

    def test_invalid_cutoffs_rejected(self):
        for ks in [(), (True,), (0,), (1, 1), (1.5,)]:
            with self.assertRaises(ValueError):
                evaluate(FixedSearch(), dataset([('multi', ['a'])]), ks)


if __name__ == '__main__':
    unittest.main()
