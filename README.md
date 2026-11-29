# LMS Retrieval Lab

[![Tests](https://github.com/efanntyo/LMS-laravel-/actions/workflows/tests.yml/badge.svg)](https://github.com/efanntyo/LMS-laravel-/actions/workflows/tests.yml)

An offline Python lesson-search prototype: validate a corpus, rank lessons with BM25 and return the evidence with source IDs. It demonstrates the retrieval and evaluation portion of an AI-assisted LMS.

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

## Next steps

- Add a labeled evaluation dataset and report recall at k.
- Compare lexical retrieval with an embedding baseline.
- Add a Laravel service adapter after defining the API contract.

See [contribution guidelines](CONTRIBUTING.md) and [license notices](THIRD_PARTY_NOTICES.md).
