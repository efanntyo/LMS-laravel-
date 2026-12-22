# Portable query-encoding walkthrough

This synthetic one-command check runs the existing service and real BM25 retriever, rather than a recording test engine. It presents the 22 December strict-decoding repair without changing runtime behavior.

After the README virtual-environment/dependency setup:

```sh
python demo_query_encoding.py
# Full regression suite:
python -m unittest discover -v
```

Use an absolute script path from another working directory if needed. The script starts an owned child service on an ephemeral loopback port from an owned temporary directory; default corpus resolution is independent of the caller directory. No manually started server, external API, credentials or private query text is needed. Existing NumPy pin and Python 3.11+ setup apply. Linux/Python 3.12.16 tested here; Windows command syntax is not a runtime-validation claim.

[Complete deterministic output](../examples/query-encoding-demo-output.json) includes:

| Control | Checked result |
| --- | --- |
| `%FF`, truncated `%C3`, overlong `%C0%AF`, encoded surrogate `%ED%A0%80`, mixed valid/invalid query | 400 with exact generic invalid-encoding JSON |
| Invalid encoded key, limit, unknown value and duplicate query value | Same generic 400 JSON |
| Known `HTTP 409 capacity` query after rejection cases | 200 with `api-validation` and exact `lesson:api-validation` citation |
| Unicode including Japanese/emoji/U+FFFD, encoded literal percent text and blank query | 200 and expected lexical abstention |
| 1,000 decoded characters / 1,001 | 200 empty results / 400 exact length-limit error |
| Health before and after requests | Exact 200 health object |
| Completion | Child stopped, owned directory removed before success stdout |

Every response checks expected status, JSON content type and byte-accurate Content-Length. Ephemeral ports are excluded from deterministic output. Valid percent-text examples use the client's query encoder; they are literal text, not raw malformed escape spelling. The Unicode positive control establishes transport acceptance, not multilingual retrieval: the tokenizer remains ASCII-only. No changed ranking, independent held-out quality result, auth, Laravel integration or production readiness is claimed.

Startup/read and request waits are bounded. Every failure path terminates/waits for the owned process, escalating to kill only if needed, and closes its pipes. Three controls verify portable full output/caller-file preservation, a copied permissive-decoding runtime causing failure without success stdout, and an injected wrong citation after actual HTTP checks. Both failure controls inspect actual child termination and temporary-directory removal; an outer timeout is not treated as success.

Run `python -m unittest test_demo_query_encoding -v` for those controls. Full suite: **37 tests/five walkthroughs**. Core service/search, corpus/labels, requirements, pinned upstream BM25 source/license/notices and previous four complete outputs remain unchanged by this presentation increment. Script/tests are original MIT work with synthetic data; no upstream code adaptation or historical client-delivery claim.
