"""Real-process controls: portable success and no false success after corruption."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class EvaluationWalkthroughTests(unittest.TestCase):
    def run_demo(self, cwd, *args, script=None):
        return subprocess.run([sys.executable, str(script or ROOT / 'demo_evaluation.py'), *args],
                              cwd=cwd, capture_output=True, text=True, timeout=45)

    def test_portable_cli_reproduces_compact_output(self):
        with tempfile.TemporaryDirectory() as directory:
            run = self.run_demo(directory)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertEqual(run.stdout, (ROOT / 'examples/evaluation-demo-output.json').read_text())
            report = json.loads(run.stdout)
            self.assertTrue(report['checks_passed'])
            self.assertEqual(report['examples']['two_source_first_hit_is_not_completeness']['recall_at_k']['1'], .5)
            self.assertEqual(report['examples']['semantic_miss']['retrieved_ids'], [])
            self.assertFalse(report['examples']['lexical_false_positive']['abstained'])

    def test_changed_aggregate_case_or_input_hash_fails_without_success_output(self):
        original = json.loads((ROOT / 'examples/evaluation-output.json').read_text())
        with tempfile.TemporaryDirectory() as directory:
            snapshot = Path(directory) / 'wrong.json'
            for location in ['aggregate', 'case', 'hash']:
                with self.subTest(location=location):
                    bad = copy.deepcopy(original)
                    if location == 'aggregate':
                        bad['macro_precision_at_k']['3'] = 1.0
                    elif location == 'case':
                        bad['cases'][0]['retrieved_ids'] = []
                    else:
                        bad['inputs_sha256']['corpus'] = '0' * 64
                    snapshot.write_text(json.dumps(bad))
                    run = self.run_demo(directory, '--snapshot', str(snapshot))
                    self.assertNotEqual(run.returncode, 0)
                    self.assertEqual(run.stdout, '')
                    self.assertIn('differs from the expected snapshot', run.stderr)

    def test_failing_actual_evaluator_cannot_print_success(self):
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            script = temporary / 'demo_evaluation.py'
            script.write_bytes((ROOT / 'demo_evaluation.py').read_bytes())
            (temporary / 'evaluate.py').write_text('raise RuntimeError("synthetic evaluator failure")\n')
            run = self.run_demo(directory, '--snapshot', str(ROOT / 'examples/evaluation-output.json'), script=script)
            self.assertNotEqual(run.returncode, 0)
            self.assertEqual(run.stdout, '')
            self.assertIn('CalledProcessError', run.stderr)


if __name__ == '__main__':
    unittest.main()
