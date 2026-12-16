# Synthetic retrieval evaluation

## Scope and provenance

Efanntyo authored `data/evaluation.json` on 30 November 2026 against the five bundled synthetic lessons. It contains 11 answerable cases and 5 negative cases, including blank/punctuation input, an unrelated topic and two out-of-scope questions with lexical overlap. Multi-source labels cover booking concurrency and input validation. No client material or external dataset is used; the new labels and evaluator are MIT licensed. The pinned Apache-2.0 BM25 implementation remains unchanged.

This is a small development fixture designed with knowledge of the corpus, not a held-out benchmark. Exact-word questions make it easier than realistic user traffic. Labels represent the author's judgment; they are not independently reviewed. A label means the lesson is relevant evidence, not that it fully answers every word of the query.

## Reproduce

Follow the README environment setup (Python 3.11+, pinned NumPy 2.3.5), then run:

```bash
python -m unittest -v
python demo.py
python evaluate.py
python evaluate.py --k 1 2 3
python demo_evaluation.py
```

The default report matches `examples/evaluation-output.json`; CI checks exact equality. It includes corpus/dataset SHA-256 hashes and unrounded per-query metrics. Search code and vendored source are versioned by the Git commit; use that commit and `requirements.txt` together with the input hashes to reproduce the result. The original recall measurement used Python 3.12.14; the additive metric report was reproduced on 12 December with Python 3.12.16 and NumPy 2.3.5. No random number generator or network is used.

Optional `--corpus` and `--dataset` accept alternative JSON files. The dataset must be an object with integer `schema_version: 1` (not boolean or float), a nonblank string `dataset_id`, and a nonempty list of case objects. Valid dataset IDs are retained without trimming. All metadata and cases are validated before calling search. Each case requires a unique nonempty ID, a string query and a list of distinct relevant lesson IDs. Unknown lesson IDs and invalid cutoffs fail before scoring. An empty label list marks a negative case; empty datasets fail. Missing metric groups are JSON `null`, never a fabricated perfect score.

## Metric definitions

For each answerable query, recall@k is the number of labeled relevant lessons retrieved in the first k results divided by the number of labeled relevant lessons. The aggregate is the unweighted mean across the 11 answerable queries. A two-source query retrieving one relevant lesson has recall 0.5. Retrieving nothing has recall 0. Negative queries are excluded from this denominator.

Unknown-query abstention is the fraction of the 5 negative queries returning an empty list. It is measured separately; a nonempty result on a negative case is an evidence false positive under these labels. This is not generated-answer accuracy. Limit k is a maximum, so fewer than k candidates is valid.

Precision@k counts labeled relevant results in the first k positions divided by **requested k**, including unfilled positions. MRR@k averages the reciprocal of the first relevant source's 1-based rank within k (zero if none). Both use the same answerable-only macro denominator as recall; negative per-case values are null and empty answerable groups yield null aggregates. Unknown-query failures remain visible separately, not counted as successful precision/MRR cases.

For the hand-ranked fixture `[c, a, b]` with relevant sources `{a, b}`, recall@2=1/2, precision@2=1/2 and reciprocal-rank@2=1/2. At k=4, precision=2/4 despite only three returned records. A missed answerable query contributes zero; adding a negative query cannot improve these answerable-only aggregates. MRR does not reward retrieving the second required source.

## Measured baseline and failure analysis

| Measure | Default result |
| --- | --- |
| Macro recall@1 | 9/11 = 0.8181818… |
| Macro recall@3 | 10/11 = 0.9090909… |
| Macro precision@1 | 10/11 = 0.9090909… |
| Macro precision@3 | 12/33 = 0.3636363… |
| MRR@1 / MRR@3 | 10/11 = 0.9090909… for both |
| Negative-query abstention | 3/5 = 0.6 |

- `q07` and `q08` each require two sources: recall@1 is 0.5 and recall@3 is 1.0, while MRR@1 is already 1.0. Precision@3 is 2/3 because the third slot is unfilled. The corpus produces at most two candidates on these answerable cases; low precision@3 here largely measures unfilled slots, not additional irrelevant candidates.
- `q11`, “prevent two customers reserving the last seat”, has no token overlap. Both relevant sources are missed. A lexical baseline cannot recognize these synonyms.
- `q15`, “Python metaclasses”, returns the Python exceptions lesson. `q16`, “maintenance warranty pricing”, returns the maintenance lesson. Shared words do not establish answerability.
- Three negatives abstain, including two invalid/empty inputs. The 60% rate must not be presented as robust out-of-domain detection.

The evaluator reports these failures without modifying ranking or introducing a tuned score threshold. The evaluation milestone has ten tests: six search tests and four evaluation tests. Hand-ranked fixtures verify partial recall, macro averaging, separate denominators, absent-group behavior and invalid annotations independently of BM25. The later local HTTP adapter adds four transport tests and two walkthrough failure checks (16 total at that increment). Three additional metric tests now bring the suite to 19, covering precision padding, first-hit/cutoff MRR, missed cases, separate negatives, absent groups and unsorted cutoffs. The updated snapshot adds fields but preserves all earlier input hashes, source order, recall and abstention values. The HTTP adapter is documented separately in [the HTTP contract](HTTP_SERVICE.md).

## Architecture and next experiment

```mermaid
flowchart TD
  A["Synthetic lessons"] --> B["LessonSearch: validate and index"]
  C["Labeled queries"] --> D["Evaluator: validate labels"]
  B --> E["Retrieve stable lesson IDs"]
  D --> E
  E --> F["Per-case recall, precision, MRR and abstention"]
  F --> G["JSON report with input hashes"]
```

Next add independently judged held-out paraphrases, then compare a pinned embedding baseline on identical inputs. Keep relevance labels and negative cases fixed during comparison; report latency and dependency cost alongside quality. No embedding model, Laravel adapter or complete LMS is delivered by this milestone.

## Inspect the result in one command

The [evaluation walkthrough](VERIFYING_EVALUATION.md) runs the real CLI outside the checkout working directory, verifies the full snapshot and prints three labeled examples without modifying inputs. Three real-process test methods bring the suite to 22, including corrupted aggregate/case/hash controls and evaluator failure without false success. It adds a demonstration, not new ranking or measurement results.

## 13 December — malformed dataset regression

The earlier evaluator accepted JSON `true` or `1.0` as schema version 1, and a missing dataset ID failed with KeyError only after retrieval. Nonobject datasets/cases also leaked AttributeError. These now raise ValueError before any search; the real CLI exits nonzero without JSON report stdout. This validates evaluation inputs, not model quality or the separate corpus contract. Extra metadata remains permitted.

Four new methods cover root/schema/identity types, case containers, validation before search (including an invalid later case), and actual CLI failures from another working directory. The suite now has 26 tests. The original valid reports and all three demo outputs remain byte-identical.

A portable negative control after environment setup, from the repository root:

```bash
python -c "import json; from pathlib import Path; r=json.loads(Path('data/evaluation.json').read_text()); r['schema_version']=True; Path('invalid-evaluation.json').write_text(json.dumps(r))"
python evaluate.py --dataset invalid-evaluation.json
# Nonzero exit with ValueError; no evaluation report on stdout.
python -c "from pathlib import Path; Path('invalid-evaluation.json').unlink()"
```

The synthetic temporary file is not an accepted annotation dataset and should not be committed. No labels, metric formulas, ranking behavior or upstream source changed.

## 16 December — stable corpus evidence

The [corpus ownership fix](CORPUS_SNAPSHOT.md) prevents caller/view/result mutations from changing IDs, evidence or citations after indexing. Three regression methods bring the suite to 29; a fourth portable walkthrough includes real HTTP retrieval and evaluation. Existing valid labels, full reports, input hashes, ranking and quality metrics are unchanged. This fixes evidence consistency in reusable Python calls; independently judged held-out evaluation remains pending.
