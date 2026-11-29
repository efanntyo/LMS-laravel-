"""Self-checking, offline lesson-search walkthrough."""
import json
from pathlib import Path
from search import LessonSearch

ROOT = Path(__file__).parent

def main():
    engine = LessonSearch(json.loads((ROOT / 'data/lessons.json').read_text()))
    cases = [('HTTP 409 capacity', 'api-validation'),
             ('Python try except', 'python-errors'),
             ('astronomy zebras', None)]
    results = []
    for query, expected in cases:
        found = engine.search(query)
        top = found[0]['id'] if found else None
        if top != expected:
            raise AssertionError(f'{query!r}: expected {expected!r}, found {top!r}')
        results.append({'query': query, 'top_lesson': top,
                        'citations': [row['citation'] for row in found]})
    print(json.dumps({'synthetic': True, 'checks_passed': True,
                      'cases': results}, indent=2))

if __name__ == '__main__':
    main()
