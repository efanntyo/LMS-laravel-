# Development milestones

## 30 November 2026 — labeled lexical evaluation

Added a reproducible evaluation command, 16 synthetic labeled cases, macro recall@k, separate negative-query abstention, input hashes and committed per-case output. Added four metric/validation tests and CI snapshot reproduction. The measured baseline exposes semantic misses and false-positive lexical matches; search behavior and upstream source are unchanged.

This is an evaluation milestone for the Python prototype, not a complete LMS application release. See [measurement definitions and limitations](EVALUATION.md).

## 3 December 2026 — local HTTP retrieval adapter

Added loopback-only GET health/search endpoints, a documented query/limit and error contract, four HTTP tests and a self-checking real-process demo. The service returns existing evidence/citation records and explicit empty-result abstention. Startup/request waits and child cleanup are bounded in the walkthrough. Fourteen tests pass and the original evaluation snapshot is unchanged. No Laravel implementation, LLM, authentication or production-service release is claimed. [Try the adapter](HTTP_SERVICE.md).
