# Verify and inspect the evaluation

After the README's Python environment setup, run:

```bash
python demo_evaluation.py
```

The script starts the real `evaluate.py` CLI with the current Python interpreter from a fresh temporary working directory. It compares the complete parsed report with `examples/evaluation-output.json`, including input hashes, all cases and aggregates. Only after equality does it print `checks_passed: true` and a compact explanation containing three actual case records. No corpus, labels, report or snapshot is rewritten.

[Expected compact output](../examples/evaluation-demo-output.json) · [Metric definitions and dataset limits](EVALUATION.md)

| Example | What to inspect |
| --- | --- |
| `q07`, two-source question | Recall@1 is 0.5 while MRR@1 is 1.0: the first relevant source does not establish completeness. Precision@3 is 2/3 because only two positions are filled. |
| `q11`, semantic paraphrase | No sources returned; recall, precision and reciprocal rank are zero despite labeled relevant lessons. |
| `q15`, lexical false positive | A result is returned although relevance labels are empty. Answerable-only metrics are null; negative abstention records the failure. |

The full report remains the primary record. Compact examples are illustrative selections, not a new dataset, ranking improvement or held-out evaluation. Precision uses requested k, so unfilled positions reduce it. The synthetic development fixture is not independently judged.

## Detect a changed expected report

`--snapshot PATH` accepts an alternate expected JSON report. This is useful for a negative control, not for changing metric inputs. For example, from the repository root:

```bash
python -c "import json; from pathlib import Path; p=Path('examples/evaluation-output.json'); r=json.loads(p.read_text()); r['macro_precision_at_k']['3']=1.0; Path('wrong-evaluation.json').write_text(json.dumps(r))"
python demo_evaluation.py --snapshot wrong-evaluation.json
# Nonzero exit, ValueError, no checks_passed output.
```

Remove the synthetic temporary file afterward. A changed case/hash also fails. Missing/malformed expected input, child failure or timeout exits unsuccessfully; a success marker is never printed before verification. Tests exercise actual child processes from an unrelated working directory, altered aggregate/case/hash controls and a deliberately failing evaluator stub. CI compares compact output too.

This checks consistency of the current checkout against its committed expectation. It does not independently attest historical execution, authenticate provenance or prove the expectation's judgments are correct. A coordinated change to the implementation and expected report requires code review and metric tests. No network service or credentials are needed.
