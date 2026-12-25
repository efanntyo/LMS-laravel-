# LMS Retrieval Lab

[![Tests](https://github.com/efanntyo/LMS-laravel-/actions/workflows/tests.yml/badge.svg)](https://github.com/efanntyo/LMS-laravel-/actions/workflows/tests.yml)

An offline Python lesson-search prototype: validate a corpus, rank lessons with BM25 and return the evidence with source IDs. It demonstrates the retrieval and evaluation portion of an AI-assisted LMS.

## Try the offline demo

Git and Python 3.11+ are required. The only third-party runtime dependency is the pinned NumPy version. No API key is required.

```bash
git clone https://github.com/efanntyo/LMS-laravel-.git lms-retrieval-lab
cd lms-retrieval-lab
```

On macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python demo.py
```

On Windows PowerShell:

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe demo.py
```

The script checks two expected source IDs and one unmatched query, prints `checks_passed: true` and exits unsuccessfully if an expectation fails. [Actual generated output](examples/demo-output.json) · [Contribution map and design decisions](docs/ENGINEERING.md).

## Run

Python 3.11+; tested locally with Python 3.12 and NumPy 2.3.5.

```bash
python -m venv .venv
# Activate the environment using your platform's standard command.
python -m pip install -r requirements.txt
python search.py "HTTP 409 capacity"
python -m unittest -v
```

The example returns `lesson:api-validation` first. Unknown terms return `[]`. All lesson data is synthetic.

## What changed from upstream

The pinned [rank_bm25](THIRD_PARTY_NOTICES.md) implementation is unchanged. The new wrapper adds corpus validation, normalized query tokenization, stable ranking, citation IDs and abstention when there is no token overlap. Regression tests cover empty input, one-document corpora, invalid limits and known source retrieval.

## Implementation boundary

This is a newly built portfolio demo, separate from the AI Strategy for LMS advisory engagement listed on [Freelancer](https://www.freelancer.com/u/efanntyo). Laravel application code remains unpublished. This repository does not currently contain a Laravel application, authentication, a database, an LLM or generated answers. Lexical matches are evidence candidates, not proof that a question is answerable.

## Reproduce the labeled evaluation

After installing the pinned dependency above, run:

```bash
python evaluate.py
python evaluate.py --k 1 2 3
```

For a self-checking walkthrough, run `python demo_evaluation.py`. It executes the real evaluator from a temporary working directory, verifies the complete committed report, and displays two-source, semantic-miss and false-positive examples. [Walkthrough and negative control](docs/VERIFYING_EVALUATION.md).

The default command emits per-query results, input SHA-256 hashes and aggregate metrics as JSON. [Committed output](examples/evaluation-output.json) · [Dataset, metric definitions and failure analysis](docs/EVALUATION.md).

| Synthetic development set | Result |
| --- | --- |
| Answerable cases | 11 |
| Unknown/invalid cases | 5 |
| Macro recall@1 / recall@3 | 0.8182 / 0.9091 |
| Macro precision@1 / precision@3 | 0.9091 / 0.3636 |
| MRR@1 / MRR@3 | 0.9091 / 0.9091 |
| Unknown-query abstention | 3/5 (60%) |

These are measurements on 16 hand-authored development cases against five synthetic lessons, not generalization evidence. Two out-of-scope questions still return lexical matches, and one semantic paraphrase misses all relevant lessons. No retrieval behavior was tuned to hide these failures. Precision uses the requested k as denominator, so unfilled result positions lower precision@3; this is not evidence that every missing position contains an irrelevant result. MRR measures only the first relevant source and cannot establish multi-source completeness.

## Next steps

The retriever now has a [read-only localhost HTTP adapter](docs/HTTP_SERVICE.md). After environment setup, run `python demo_service.py` for an isolated real-process health/search/citation/abstention and 400/404/405 rejection walkthrough, or `python service.py --port 8000` for manual GET requests. It verifies error payloads and stops its child process, including on failed checks. No LLM, external API key or Laravel runtime is involved. At the initial HTTP increment, HTTP/walkthrough and metric/evaluation tests brought the suite to 26. Dataset metadata and case containers are validated before search; malformed input fails without a report. Ranking and labels remain unchanged; the evaluation report includes precision@k and MRR@k.

- Expand the synthetic development set and add independently judged held-out questions.
- Compare lexical retrieval with an embedding baseline.
- Implement a Laravel consumer of the documented local retrieval contract after defining its authentication and deployment requirements.

See [contribution guidelines](CONTRIBUTING.md) and [license notices](THIRD_PARTY_NOTICES.md).

## Stable corpus snapshots

Run `python demo_snapshot.py` to verify that caller/view/result mutations cannot rewrite indexed evidence, including through the local HTTP adapter and evaluator. [Reproduced defect, ownership contract and limits](docs/CORPUS_SNAPSHOT.md). At that increment the suite had 29 methods and four walkthroughs; ranking and the prior evaluation snapshot remain unchanged.

## Malformed HTTP target handling

The local adapter now returns generic 400 JSON when its URL parser rejects a request target, rather than closing the connection after a worker exception. [Raw-HTTP reproduction, positive controls and exact scope](docs/HTTP_SERVICE.md#19-december--malformed-request-target-regression). The current suite has 41 tests/five demos; existing retrieval rankings and evaluation results are unchanged.

The HTTP adapter also rejects invalid UTF-8 query bytes before retrieval while retaining valid Unicode and URL-decoding behavior. [Reproduced defect, three HTTP controls and exact boundary](docs/HTTP_SERVICE.md#22-december--strict-query-utf-8-decoding). The suite now contains 41 tests/five walkthroughs.

Try `python demo_query_encoding.py` for the [portable real-service encoding walkthrough](docs/QUERY_ENCODING_DEMO.md), including complete output, continued retrieval after rejected input and actual child-cleanup controls.

The [corpus constructor guard](docs/CORPUS_VALIDATION.md) rejects malformed required fields and blank/non-string IDs before indexing. This fixes numeric-ID citation failures while retaining valid corpus snapshots and all evaluation outputs. Run `python3 -m unittest test_corpus_validation -v`; the current suite has 41 methods/five walkthroughs.
