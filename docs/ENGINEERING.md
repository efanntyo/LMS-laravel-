# Engineering notes and contribution boundary

| Component | Origin | New portfolio contribution |
| --- | --- | --- |
| BM25Okapi scoring | Unmodified rank_bm25 at the pinned commit in THIRD_PARTY_NOTICES.md | Used through an application wrapper; no claim to the ranking algorithm |
| Corpus and query handling | New wrapper | Consistent normalization, empty corpus/vocabulary checks, duplicate ID checks and stable tie-breaking |
| Evidence interface | New wrapper | Lesson IDs and explicit citations; no results when query tokens do not overlap the corpus |
| Local HTTP contract | New standard-library adapter | Read-only loopback GET endpoints, bounded query/limit validation, generic retrieval errors and an isolated child-process walkthrough |
| Evaluation | New synthetic labels and metric runner | Macro recall/precision/MRR@k with explicit denominators, per-query traces, unknown-query abstention, SHA-256 input hashes and hand-calculated metric tests |
| Demonstration | New synthetic data and script | Self-checking known-answer and unknown-query examples |

## Why these choices

- An offline lexical baseline can be reproduced without API credentials or an LLM provider.
- Small corpora can yield zero or negative BM25Okapi scores for matching tokens. Filtering by a positive score would incorrectly discard such matches, so the wrapper checks lexical overlap before ranking.
- A match is a candidate lesson, not a generated answer or a guarantee of answerability. The demo checks three synthetic examples; a separate [development evaluation](EVALUATION.md) measures recall and unknown-query behavior without establishing general quality.
- Tie-breaking by lesson ID makes equal-score results stable. Tokenization currently extracts ASCII letters and digits, so multilingual retrieval is not established.
- The source implementation is vendored unchanged and retains its Apache-2.0 license. New application code is MIT licensed.

## Data path

| Step | Responsibility |
| --- | --- |
| JSON lessons | Synthetic source records with stable IDs |
| LessonSearch construction | Validate and index searchable text |
| Query path | Normalize, filter candidates, rank and attach citations |
| Demo/regression checks | Compare known source IDs and verify empty results for an unmatched query |

The labeled evaluation milestone is implemented; see [definitions and measured limitations](EVALUATION.md). Next: independently judged data and an embedding comparison. Laravel integration remains planned, not implemented.

The [local HTTP adapter](HTTP_SERVICE.md) reuses LessonSearch without changing ranking, tokenization or evaluation labels. Four new HTTP tests and a real-process demo verify the transport boundary. It is a Python prototype for a future consumer, not an implemented Laravel integration or production web service.

The HTTP walkthrough also checks health and three error contracts. Its request helper handles expected HTTP errors as inspectable JSON responses, while unexpected statuses still fail. Two fault-injection tests retain actual child processes/network requests and change only one returned payload, proving cleanup and absence of false success after early or late failures. The service implementation and retrieval snapshots remain unchanged.

The [evaluation walkthrough](VERIFYING_EVALUATION.md) delegates to the actual CLI and compares the full expected report before printing its compact explanation. It does not duplicate metric formulas; existing hand-ranked tests remain the correctness controls. Three real-process controls verify portability and failure output.

The evaluator now rejects malformed dataset metadata/container types before retrieval. Schema version requires integer 1, excluding booleans/floats; dataset IDs must be nonblank strings. A search spy and real CLI controls verify early failure/no report. Corpus/search validation remains a separate contract, and valid metric results remain unchanged.

The [25 December corpus guard](CORPUS_VALIDATION.md) now checks lesson object/ID/text fields before tokenization or BM25 construction. It fixes a reproduced integer-ID constructor success followed by citation failure and rejects blank IDs with consistent corpus errors. Valid iterables, Unicode IDs, extra metadata and detached ownership remain supported. This does not add metadata serialization or general JSON-schema validation; ranking, labels and vendored upstream remain unchanged.
