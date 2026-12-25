"""Offline evidence retrieval; no generated answers or external API calls."""
from copy import deepcopy
import argparse
import json
import re
from pathlib import Path
from vendor.rank_bm25 import BM25Okapi

def tokenize(text):
    return re.findall(r"[a-z0-9]+", text.lower())

class LessonSearch:
    def __init__(self, lessons):
        if isinstance(lessons, (str, bytes, dict)):
            raise ValueError("Corpus must be an iterable of lesson objects")
        try:
            records = list(lessons)
        except TypeError as error:
            raise ValueError("Corpus must be an iterable of lesson objects") from error
        self._lessons = deepcopy(records)
        if not self._lessons:
            raise ValueError("Provide at least one lesson")
        # Validate every record before tokenization or building the index.
        for item in self._lessons:
            if not isinstance(item, dict):
                raise ValueError("Each lesson must be an object")
            if not isinstance(item.get('id'), str) or not item['id'].strip():
                raise ValueError("Lesson IDs must be nonblank strings")
            if not isinstance(item.get('title'), str) or not isinstance(item.get('text'), str):
                raise ValueError("Lesson title and text must be strings")
        ids = [item['id'] for item in self._lessons]
        if len(set(ids)) != len(ids):
            raise ValueError("Lesson IDs must be unique")
        corpus = [tokenize(item['title'] + ' ' + item['text']) for item in self._lessons]
        if any(not tokens for tokens in corpus):
            raise ValueError("Every lesson needs searchable text")
        self.index = BM25Okapi(corpus)
        self._corpus = corpus

    @property
    def lessons(self):
        """Detached metadata view; mutate it without changing indexed evidence."""
        return deepcopy(self._lessons)

    @property
    def corpus(self):
        """Detached token view, not a live index-editing API."""
        return deepcopy(self._corpus)

    def search(self, query, limit=3):
        if type(limit) is not int or limit < 1:
            raise ValueError("limit must be a positive integer")
        tokens = tokenize(query)
        if not tokens:
            return []
        scores = self.index.get_scores(tokens)
        # Match evidence by token overlap: BM25 scores can be zero or negative
        # for tiny corpora, so a positive-score filter would hide valid matches.
        candidates = [i for i, doc in enumerate(self._corpus) if set(tokens).intersection(doc)]
        ranked = sorted(candidates, key=lambda i: (-float(scores[i]), self._lessons[i]['id']))
        return [dict(deepcopy(self._lessons[i]), score=round(float(scores[i]), 6),
                     citation='lesson:' + self._lessons[i]['id']) for i in ranked[:limit]]

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('query')
    args = parser.parse_args()
    path = Path(__file__).parent / 'data/lessons.json'
    engine = LessonSearch(json.loads(path.read_text()))
    print(json.dumps(engine.search(args.query), indent=2))
