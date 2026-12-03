# Local retrieval HTTP contract

This new Python adapter exposes the existing lexical retriever for local experiments. It is not a Laravel application, authenticated backend, generated-answer service or production web server. All bundled data is synthetic. The pinned BM25 source and retrieval/evaluation behavior are unchanged.

## Quickstart

Install the pinned dependency using the README virtual-environment instructions, then run:

```bash
python demo_service.py
```

The walkthrough starts a real child-process service on an ephemeral loopback port from a different working directory. It checks health, a known source/citation, an unmatched query, invalid-limit rejection (400), unknown-route rejection (404), and POST rejection (405 with Allow: GET). It checks exact error payloads, then terminates and waits for the process. Startup and request waits have timeouts. Expected output includes `checks_passed: true`, `api-validation` for the first query, an empty list for the second, `health_checked: true`, rejection statuses [400,404,405] and `service_stopped: true`. [Complete actual output](../examples/service-demo-output.json). It exits nonzero if startup or any response check fails.

To keep the service running manually:

```bash
python service.py --port 8000
curl "http://127.0.0.1:8000/health"
curl "http://127.0.0.1:8000/search?query=HTTP%20409%20capacity&limit=1"
```

Stop with Ctrl+C. On Windows the same Python commands work in the activated environment; use `curl.exe` for the examples. `--port 0` selects a free port and prints the actual URL. `--corpus PATH` accepts a synthetic lesson JSON file; default corpus resolution is independent of the working directory. There is no host-binding option: the adapter binds only `127.0.0.1`.

## Request and response

| Request | Response |
| --- | --- |
| `GET /health` | 200, `{"status":"ok","mode":"synthetic-retrieval"}` |
| `GET /search?query=...&limit=1` | 200, object containing `results` and `abstained` |
| Empty or unmatched query | 200, `{"results":[],"abstained":true}` |
| Missing/repeated query, repeated limit or unknown parameter | 400, validation error |
| Invalid limit or query over 1,000 decoded characters | 400, validation error |
| Unknown GET path | 404, `{"error":"Route not found"}` |
| POST | 405, `Allow: GET` |
| Unexpected retrieval failure | 500, generic `{"error":"Retrieval failed"}` |

`query` is required exactly once; a blank value is valid. `limit` defaults to 3 and accepts the decimal strings 1 through 10; signs, leading zeros, blanks, fractions and Boolean strings are rejected. URL-encode spaces and reserved characters with your client's query encoder. The adapter decodes Unicode query strings, but the existing tokenizer only matches ASCII letters/digits; multilingual retrieval is not established.

Results retain `id`, `title`, `text`, `score` and `citation` from `LessonSearch`. The example returns one result with `id: api-validation` and `citation: lesson:api-validation`. Scores are BM25 values, not probabilities or confidence. `abstained` means no lexical candidate, not robust answerability detection. JSON includes Content-Type and byte-accurate Content-Length headers.

## Validation and limits

Four HTTP tests run a real loopback server and check query forwarding/encoding, limits and malformed contract requests, health/routing/methods, blank-input abstention, and failure-message redaction. Two additional walkthrough failure tests keep the real child process and HTTP requests, inject an incorrect health or late rejection payload, then verify an exception, no false-success output, stopped child and removed temporary directory. The complete suite has 16 tests. CI also runs both demos and reproduces the original evaluation JSON exactly. Locally verified on Python 3.12.16/Linux and NumPy 2.3.5. Windows command syntax is documented but was not runtime-tested here.

The standard-library HTTP server is for local synthetic demos only. No TLS, authentication, browser UI, CORS policy, rate limiting, request isolation, deployment hardening or durable storage is implemented. Other unsupported HTTP methods retain standard-library behavior. Queries travel in URLs, so use no private text; the adapter itself suppresses access logging. No new client credentials or external service is required. A future Laravel consumer still needs its own authentication, transport and error-handling design; no Laravel integration is claimed.
