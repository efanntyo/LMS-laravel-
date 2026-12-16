# Stable corpus ownership during retrieval

Python 3.11+ and the pinned NumPy dependency from the README:

```sh
python demo_snapshot.py
python -m unittest -v
```

[Complete actual walkthrough output](../examples/snapshot-demo-output.json). The self-checking demo uses one synthetic lesson, mutates the caller's list/record/nested metadata, mutates metadata/token views and a returned result, then checks direct search, labeled evaluation and a real localhost HTTP request. It closes its server and exits nonzero on drift. An absolute script path also works from another working directory.

## Reproduced defect

At `170dbfc9ac81e8daa36370b47ad46bb2ca7cae0f`, `LessonSearch` copied the input list but retained its lesson dictionaries. The BM25 token index was built once. Later caller mutation could change IDs/content/citations without rebuilding that index:

```python
from search import LessonSearch
rows = [{'id': 'original', 'title': 'Alpha', 'text': 'alpha source'}]
engine = LessonSearch(rows)
rows[0].update(id='changed', title='Different', text='unrelated replacement')
print(engine.search('alpha')[0]['citation'])
# Earlier version: lesson:changed, backed by replacement text without alpha.
# Fixed version: lesson:original, backed by the indexed alpha source.
```

This was observed through the reusable in-process API. Normal CLI use with the unmodified bundled corpus was not shown to drift. Returning a shallow result dictionary also exposed nested metadata by reference. A consistent citation must refer to the evidence actually indexed; changing a list owned by the caller must not silently rewrite that evidence.

## Implemented ownership boundary

The constructor consumes the iterable once and deep-copies the supplied JSON-style lesson records before indexing. The private stored records back retrieval. Public `lessons` and `corpus` properties return detached metadata/token snapshots; returned result records also deep-copy nested metadata. The evaluator can still inspect lesson IDs through the public property. Existing record shape, score rounding, ranking/tie-breaks and valid CLI output are preserved.

These views are inspection copies, not live corpus editors. To intentionally change source content, construct a new LessonSearch and evaluate that new version. Copying adds allocation/work; no performance improvement is claimed. This is ordinary object ownership, not a security sandbox against code editing private attributes or the underlying BM25 index. Corpus validation rules remain unchanged; no new schema validator, embedding model, held-out judging or accuracy gain is claimed.

All three new regression methods failed on the unchanged earlier source and pass after the fix: constructor/iterable/nested ownership, public views/returned-result isolation, and a portable real HTTP/evaluation demo. The suite now has 29 methods and four walkthroughs. The original three walkthrough outputs and complete labeled evaluation report remain byte-identical, including corpus/dataset hashes and ranking metrics. Vendored Apache-2.0 BM25 bytes/notices and labels/corpus are unchanged; this repair is original Efanntyo MIT work with synthetic data.
