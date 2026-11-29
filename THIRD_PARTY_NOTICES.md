# Third-party code

`vendor/rank_bm25.py`: Dorian Brown and rank_bm25 contributors, Apache-2.0.
Source: https://github.com/dorianbrown/rank_bm25/blob/47aa3ddf8dc1ebeb7ef4e65f2b4536af44594099/rank_bm25.py
Commit: `47aa3ddf8dc1ebeb7ef4e65f2b4536af44594099`.
The source is vendored unchanged; the complete license is in `vendor/LICENSE.rank_bm25`.

Efanntyo's new application layer adds corpus validation, normalized tokenization, citation-bearing results, rejection of unmatched queries, stable ranking and regression tests. It uses BM25Okapi; it does not implement an LLM, embeddings or a complete RAG system.

Original application code is MIT licensed. The vendor code retains Apache-2.0.
