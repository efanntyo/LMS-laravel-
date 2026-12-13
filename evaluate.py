"""Evaluate synthetic development labels; no answer generation or score threshold."""
import argparse
import hashlib
import json
from pathlib import Path
from search import LessonSearch

ROOT = Path(__file__).resolve().parent


def evaluate(engine, dataset, ks=(1, 3)):
    """Macro recall/precision/MRR on answerable cases; separate negative abstention."""
    if not ks or any(type(k) is not int or k < 1 for k in ks) or len(set(ks)) != len(ks):
        raise ValueError('ks must contain distinct positive integers')
    if not isinstance(dataset, dict):
        raise ValueError('Evaluation dataset must be an object')
    if type(dataset.get('schema_version')) is not int or dataset['schema_version'] != 1:
        raise ValueError('Unsupported evaluation schema')
    dataset_id = dataset.get('dataset_id')
    if not isinstance(dataset_id, str) or not dataset_id.strip():
        raise ValueError('Dataset ID must be a nonblank string')
    cases = dataset.get('cases')
    if not isinstance(cases, list) or not cases:
        raise ValueError('Evaluation cases must be a nonempty list')
    known_ids = {lesson['id'] for lesson in engine.lessons}
    seen = set()
    # Validate the entire dataset before scoring any case.
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError('Each evaluation case must be an object')
        case_id = case.get('id')
        relevant = case.get('relevant_ids')
        if not isinstance(case_id, str) or not case_id or case_id in seen:
            raise ValueError('Case IDs must be nonempty and unique')
        seen.add(case_id)
        if not isinstance(case.get('query'), str):
            raise ValueError('Each query must be a string')
        if (not isinstance(relevant, list) or any(not isinstance(i, str) for i in relevant)
                or len(set(relevant)) != len(relevant) or not set(relevant) <= known_ids):
            raise ValueError('Relevance labels must be unique known lesson IDs')
    rows = []
    for case in cases:
        relevant = set(case['relevant_ids'])
        retrieved = [item['id'] for item in engine.search(case['query'], limit=max(ks))]
        rows.append({
            'id': case['id'], 'query': case['query'],
            'relevant_ids': case['relevant_ids'], 'retrieved_ids': retrieved,
            'recall_at_k': {str(k): len(relevant.intersection(retrieved[:k])) / len(relevant)
                            for k in ks} if relevant else None,
            'precision_at_k': {str(k): len(relevant.intersection(retrieved[:k])) / k
                               for k in ks} if relevant else None,
            'reciprocal_rank_at_k': {
                str(k): next((1 / rank for rank, source_id in enumerate(retrieved[:k], 1)
                              if source_id in relevant), 0.0) for k in ks
            } if relevant else None,
            'abstained': not retrieved,
        })
    answerable = [row for row in rows if row['relevant_ids']]
    unknown = [row for row in rows if not row['relevant_ids']]
    return {
        'dataset_id': dataset['dataset_id'],
        'counts': {'total': len(rows), 'answerable': len(answerable), 'unknown': len(unknown)},
        'macro_recall_at_k': {str(k): sum(r['recall_at_k'][str(k)] for r in answerable) / len(answerable)
                              if answerable else None for k in ks},
        'macro_precision_at_k': {
            str(k): sum(r['precision_at_k'][str(k)] for r in answerable) / len(answerable)
            if answerable else None for k in ks},
        'mean_reciprocal_rank_at_k': {
            str(k): sum(r['reciprocal_rank_at_k'][str(k)] for r in answerable) / len(answerable)
            if answerable else None for k in ks},
        'unknown_abstention_rate': sum(r['abstained'] for r in unknown) / len(unknown) if unknown else None,
        'cases': rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--corpus', type=Path, default=ROOT / 'data/lessons.json')
    parser.add_argument('--dataset', type=Path, default=ROOT / 'data/evaluation.json')
    parser.add_argument('--k', type=int, nargs='+', default=[1, 3])
    args = parser.parse_args()
    corpus_bytes, dataset_bytes = args.corpus.read_bytes(), args.dataset.read_bytes()
    report = evaluate(LessonSearch(json.loads(corpus_bytes)), json.loads(dataset_bytes), tuple(args.k))
    report['inputs_sha256'] = {'corpus': hashlib.sha256(corpus_bytes).hexdigest(),
                              'dataset': hashlib.sha256(dataset_bytes).hexdigest()}
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
