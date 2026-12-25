# Development milestones

## 25 December 2026 — corpus validation before indexing

Required lesson object/field types and nonblank string IDs are now checked before tokenization/index construction. Reproduced numeric IDs previously constructed successfully but failed later during citation attachment; blank IDs produced unusable citation suffixes. Four controls bring the suite to 41 methods, including a real invalid-corpus service startup rejection and retained iterable/Unicode-ID/metadata behavior. Five walkthroughs and complete development evaluation output remain unchanged. No ranking, corpus/label, dependency, upstream source or HTTP route changes. [Contract, reproduction and limitations](CORPUS_VALIDATION.md). This is a bounded Python prototype fix, not a complete LMS release.

## 30 November 2026 — labeled lexical evaluation

Added a reproducible evaluation command, 16 synthetic labeled cases, macro recall@k, separate negative-query abstention, input hashes and committed per-case output. Added four metric/validation tests and CI snapshot reproduction. The measured baseline exposes semantic misses and false-positive lexical matches; search behavior and upstream source are unchanged.

This is an evaluation milestone for the Python prototype, not a complete LMS application release. See [measurement definitions and limitations](EVALUATION.md).

## 3 December 2026 — local HTTP retrieval adapter

Added loopback-only GET health/search endpoints, a documented query/limit and error contract, four HTTP tests and a self-checking real-process demo. The service returns existing evidence/citation records and explicit empty-result abstention. Startup/request waits and child cleanup are bounded in the walkthrough. Fourteen tests pass and the original evaluation snapshot is unchanged. No Laravel implementation, LLM, authentication or production-service release is claimed. [Try the adapter](HTTP_SERVICE.md).

### Evening walkthrough extension

The same HTTP demo now verifies health and 400/404/405 rejection payloads, including Allow: GET, before reporting success. Two fault-injection checks prove that early health and late rejection mismatches still stop the real child process, remove its temporary working directory and print no false success. The suite now contains 16 tests. Existing retrieval/evaluation logic and service endpoints are unchanged; this extends the runnable demonstration rather than claiming a new application release.

## 12 December 2026 — ranking-quality measurement

Added per-case and macro precision@k and MRR@k to the development evaluator. Precision divides by requested k, so unfilled slots count against it; MRR stops at the first relevant source. Three hand-ranked metric tests bring the suite to 19. The regenerated report preserves earlier source order, hashes, recall and negative abstention. Ranking, upstream source, labels, corpus and transport remain unchanged. These are richer measurements, not a retrieval improvement or independently judged benchmark. See [definitions and measured limitations](EVALUATION.md).

### Evening evaluation walkthrough

Added `python demo_evaluation.py`: actual portable evaluator invocation, complete snapshot equality, compact two-source/miss/false-positive records and explicit failure controls. Three new real-process test methods bring the suite to 22. CI verifies the compact output; existing ranking, evaluator, labels and full evaluation snapshot remain unchanged. [Try it and its negative control](VERIFYING_EVALUATION.md).

## 13 December 2026 — evaluation input validation fix

Reproduced boolean/float schema acceptance and late missing-ID failure after retrieval. Dataset object/schema/ID/case-container validation now raises ValueError before any search. Four new methods (26 total tests) include an invalid later case and actual CLI rejection without report output. All prior valid reports/demos, metrics, labels and ranking remain unchanged. [Contract and negative control](EVALUATION.md#13-december--malformed-dataset-regression).

## 19 December 2026 — request-target parser error response

Fixed a reproduced URL-parsing exception that closed malformed absolute-form HTTP requests without a response. The adapter now returns generic 400 JSON before routing/search. Two real-socket methods (31 total) check invalid targets, continued health, no retrieval/worker errors and preserved valid absolute-form/bracket-query behavior. All four prior demos and the evaluation report are unchanged. This is an adapter robustness repair, not a ranking improvement, complete URL validator or production-service release. [Reproduce](HTTP_SERVICE.md#19-december--malformed-request-target-regression).
