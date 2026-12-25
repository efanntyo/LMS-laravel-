# Corpus validation before indexing

Implemented 25 December 2026. Use synthetic lesson records with a nonblank string `id`, string `title` and string `text`. IDs must be unique. The combined title/text must contain searchable ASCII tokens, as before. An empty title is valid when text supplies searchable content. Unicode IDs and extra metadata are retained unchanged; nonblank IDs are not trimmed or normalized. Tokenization remains ASCII-only and does not establish multilingual retrieval.

```python
from search import LessonSearch

engine = LessonSearch([{
    'id': 'synthetic-python', 'title': 'Python', 'text': 'Python exceptions',
    'metadata': {'tags': ['synthetic']},
}])
assert engine.search('python')[0]['citation'] == 'lesson:synthetic-python'
```

The constructor accepts finite iterables of lesson dictionaries, including generators. Scalar strings/bytes, dictionary containers and noniterables are rejected as corpus errors. Every row's object/field types and nonblank ID are checked before tokenization or BM25 construction. Missing/non-string title or text and missing/non-string/blank IDs raise `ValueError`; duplicate IDs and unsearchable records retain their existing rejection. Caller data, metadata views and returned results remain detached snapshots. No correction, string conversion, whitespace trimming or silent row dropping is performed.

## Reproduced gap

Before this change, `LessonSearch([{'id': 7, 'title': 'Python', 'text': 'Python exceptions'}])` constructed an index successfully, then `search('python')` raised `TypeError` while attaching a citation. Empty/whitespace IDs also constructed successfully and returned `lesson:` / `lesson:   `. Other malformed fields produced incidental `KeyError`, `AttributeError` or `TypeError`. A malformed later row could therefore reach tokenization/index setup rather than failing through a consistent constructor contract.

Run the focused regression controls:

```sh
python3 -m unittest test_corpus_validation -v
```

The initial three methods failed on the baseline with five assertion failures and 16 error subcases; the valid iterable/metadata control passed. Four final methods cover malformed records in a later row with an index spy and input retention, scalar/container rejection, valid generator/Unicode-ID/metadata behavior, and actual service CLI startup rejection before listening. CLI fixtures use an isolated temporary JSON file, ephemeral port and another working directory; invalid files are retained byte-for-byte and no server URL is printed. Timeout is a failed test, never successful rejection.

On Python 3.12.16 with pinned NumPy 2.3.5, all **41 methods** passed, zero failures/skips. All **five existing walkthroughs** and the complete development evaluation output remain identical to their committed snapshots. The 16 development labels, lesson fixtures, ranking, tie-breaking, tokenization, HTTP routes and pinned Apache-2.0 upstream implementation remain unchanged. New wrapper validation is original MIT portfolio code; no upstream source is modified.

## Limits and next work

This validates the wrapper's required fields, not a general JSON schema, arbitrary Python object safety, metadata serialization, corpus size, duplicates by semantic meaning or evidence correctness. A generator is materialized in memory; infinite/unbounded inputs are unsupported. Valid metadata should remain JSON-serializable for the HTTP adapter. Failed construction does not expose a usable engine; it does not remove or rewrite a user's file. Laravel integration, independent held-out judgments, embedding comparisons and authenticated deployment remain separate pending milestones. This is a new synthetic prototype repair, not a historical client delivery or complete LMS release.
