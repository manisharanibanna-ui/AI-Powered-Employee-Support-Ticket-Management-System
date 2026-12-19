# Cost and Latency Evidence

## Purpose

This document records the cost and latency evidence already captured in the
repository's existing Gemini integration and feature-testing documentation.
It does not add new measurements or provider calls.

## Recorded live checks

| Check | Recorded result | Latency |
|---|---|---:|
| Gemini connection check | Successful | 3,236 ms |
| Employee assistant live check | Accepted output | Not recorded |
| Ticket summary live check | Accepted output | 5,218 ms |
| Agent response draft live check | Timed out; fallback used | 30,539 ms |

The Gemini connection check verified only that the configured provider adapter
could complete a minimal chat-completion request. The employee assistant and
ticket summary checks each produced accepted live output in limited
verification, but the live agent response-draft check timed out and the
application used fallback output.

## Cost and token usage

- API cost was not measured.
- Aggregate token usage was not captured.
- No cost estimate or average latency can be claimed from these isolated checks.

## Limitations

These are limited synthetic-data checks, not production benchmarks. They do
not establish provider availability, response quality, repeated performance,
cost per request, or operational business benefit.
