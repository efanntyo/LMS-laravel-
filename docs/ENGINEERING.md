# Engineering notes and contribution boundary

| Component | Origin | New portfolio contribution |
| --- | --- | --- |
| BM25Okapi scoring | Unmodified rank_bm25 at the pinned commit in THIRD_PARTY_NOTICES.md | Used through an application wrapper; no claim to the ranking algorithm |
| Corpus and query handling | New wrapper | Consistent normalization, empty corpus/vocabulary checks, duplicate ID checks and stable tie-breaking |
| Evidence interface | New wrapper | Lesson IDs and explicit citations; no results when query tokens do not overlap the corpus |
| Demonstration | New synthetic data and script | Self-checking known-answer and unknown-query examples |

## Why these choices

- An offline lexical baseline can be reproduced without API credentials or an LLM provider.
- Small corpora can yield zero or negative BM25Okapi scores for matching tokens. Filtering by a positive score would incorrectly discard such matches, so the wrapper checks lexical overlap before ranking.
- A match is a candidate lesson, not a generated answer or a guarantee of answerability. The demo checks three synthetic examples; this is not a recall benchmark or a general quality measurement.
- Tie-breaking by lesson ID makes equal-score results stable. Tokenization currently extracts ASCII letters and digits, so multilingual retrieval is not established.
- The source implementation is vendored unchanged and retains its Apache-2.0 license. New application code is MIT licensed.

## Data path

| Step | Responsibility |
| --- | --- |
| JSON lessons | Synthetic source records with stable IDs |
| LessonSearch construction | Validate and index searchable text |
| Query path | Normalize, filter candidates, rank and attach citations |
| Demo/regression checks | Compare known source IDs and verify empty results for an unmatched query |

Next measurement milestone: a separate labeled question set with recall@k, unknown-query behavior and dataset provenance. Laravel integration remains planned, not implemented.
