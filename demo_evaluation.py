"""Verify the real evaluation CLI and explain selected synthetic failure cases."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--snapshot', type=Path, default=ROOT / 'examples/evaluation-output.json')
    args = parser.parse_args()
    expected = json.loads(args.snapshot.read_text())
    # Run the real portable CLI; neither import nor duplicate its metric implementation.
    with tempfile.TemporaryDirectory(prefix='lms-evaluation-') as directory:
        completed = subprocess.run([sys.executable, str(ROOT / 'evaluate.py')],
                                   cwd=directory, capture_output=True, text=True,
                                   check=True, timeout=30)
    report = json.loads(completed.stdout)
    if report != expected:
        raise ValueError('Evaluation report differs from the expected snapshot')
    cases = {row['id']: row for row in report['cases']}
    output = {
        'dataset_id': report['dataset_id'],
        'counts': report['counts'],
        'macro_recall_at_k': report['macro_recall_at_k'],
        'macro_precision_at_k': report['macro_precision_at_k'],
        'mean_reciprocal_rank_at_k': report['mean_reciprocal_rank_at_k'],
        'unknown_abstention_rate': report['unknown_abstention_rate'],
        'examples': {
            'two_source_first_hit_is_not_completeness': cases['q07'],
            'semantic_miss': cases['q11'],
            'lexical_false_positive': cases['q15'],
        },
        'checks_passed': True,
    }
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == '__main__':
    main()
