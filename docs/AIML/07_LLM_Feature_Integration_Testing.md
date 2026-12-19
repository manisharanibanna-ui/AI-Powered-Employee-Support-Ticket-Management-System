# Activity 07: LLM Feature Integration Testing

## Scope and approach

This activity verifies the employee support assistant, ticket summaries, and
support-agent response drafts with the existing Gemini-compatible LLM adapter.
Automated tests use deterministic mocked provider responses. A small number of
live checks used only synthetic issue text and a temporary SQLite database.
This follow-up makes a narrow response-draft prompt change; it does not change
ticket workflows, datasets, or prior activity documents.

## Automated integration coverage

`tests/test_llm_features.py` adds four feature-level tests:

- The employee assistant receives a mocked relevant follow-up; the existing
  classifier suggests Hardware and retrieval returns `KB-HW-002`. A draft does
  not create a ticket, a declined confirmation does not create one, and an
  explicitly confirmed draft does.
- The summary and agent response draft use mocked LLM output. The response
  includes existing knowledge-base guidance, and the persisted ticket fields
  remain identical after the AI-assistance endpoint is called.
- Provider unavailability returns local fallback results for the assistant,
  summary, and response draft without changing ticket fields.
- A test-only credential canary and simulated provider detail do not appear in
  captured provider logs.

The existing JavaScript dashboard tests also verify that agents can edit a
draft, must explicitly approve it before copying, and do not send it
automatically. These tests are separate from the Python-mocked provider tests.
Existing AI tests verify classifier predictions, abstention, and knowledge
retrieval.

## Root cause and correction

A captured Gemini response had HTTP 200 and `Content-Type: application/json`,
but its first choice contained only `message.role`; `message.content` was
absent and `finish_reason` was `length`. For that request, `max_tokens` was
180, `prompt_tokens` was 441, and `completion_tokens` was 0. The output budget
was exhausted before Gemini returned visible answer text. The adapter required
`choices[0].message.content` to be a non-empty string, so it correctly rejected
the response as `invalid_response` and the feature used its fallback.

For Google Gemini endpoints only, the adapter now sends
`reasoning_effort: low` and reserves its bounded 800-token limit for the short
feature output. Other OpenAI-compatible providers retain the caller's existing
token limit and request fields. A length-finished response without visible
content now produces a safe, specific diagnostic while still falling back.
Mocked tests cover these request parameters and the observed truncated
response shape. `reasoning_effort: minimal` was also tried but Gemini returned
HTTP 400 stating that this level is unsupported for the configured model; the
adapter therefore uses `low`.

### Agent response-draft rejection and timeout

The draft generator previously sent the full ticket and selected article even
though Gemini was asked to generate only a neutral opening sentence. The
prompt allowed varied wording, but the parser requires raw JSON with an
`opening` value matching a narrow full-string allowlist. Safe paraphrases or
extra formatting could therefore be rejected as `output_rejected`.

The prompt now requests exactly the existing safe JSON acknowledgement and
sends only a short task instruction. The application still builds the rest of
the draft from the ticket and matching knowledge article, and the fallback and
agent approval controls are unchanged. The mocked feature test checks that
unneeded ticket text is no longer sent with this acknowledgement request.

## Live Gemini checks

Live checks used the configured `gemini-4-hydrogen` model and synthetic
content. The agent ticket existed only in a temporary SQLite database, removed
after each check.

| Feature | Live result after correction | Latency |
|---|---|---:|
| Employee assistant | One request returned accepted `live_llm` output; another request fell back on `provider_http_error` | Not recorded for the accepted request |
| Ticket summary | Accepted `live_llm` output with a source-validated excerpt | 5,218 ms |
| Agent response draft | The single live test after the prompt change fell back with `provider_timeout`; no response text was received | 30,539 ms |

**Not all three live features passed.** The assistant
and summary each produced accepted live output at least once, but the
agent-response draft did not. The draft's one controlled live test exceeded
the configured 30-second timeout, so no live draft is claimed. A timeout
contains no provider response body and does not establish a model-output
validation failure.

In the live assistant check, the classifier suggested Hardware, retrieval
returned `KB-HW-002`, and no ticket was created before employee confirmation.
The agent-assistance check left the stored ticket fields unchanged. The current
ticket schema has no `priority` or `assigned_team` columns; available status,
category, impact, urgency, text, and timestamps remained unchanged. Existing
JavaScript tests continue to verify that an agent must approve a draft before
copying it and that copying does not send it.

## Test results

Historical Activity 07 verification at the time of this document:

- Python: **54 tests passed**.
- Focused Python: **7 agent-assistance tests** and **4 LLM feature tests**
  passed.
- The existing JavaScript dashboard suite previously passed **3 tests** with
  syntax checks for all 3 JavaScript files. JavaScript was unchanged and was
  not rerun in this follow-up.

Latest recorded final regression verification: **60 Python tests passed**
and **4 JavaScript tests passed**. These later totals supersede the historical
suite totals above as current regression results. They do not change the live
Gemini feature results below.

The feature-level mock tests confirm the expected workflows and fallback
behavior, but they do not prove live Gemini feature output quality. The
test-only credential canary was absent from captured logs; the real API key
was not printed or included in test reports.

## Remaining issue

The token-exhaustion cause of the original `invalid_response` is identified
and addressed. The targeted draft prompt removes unnecessary context and
wording ambiguity, but its single live test timed out at the provider boundary.
Intermittent provider errors/timeouts remain, and the response-draft path has
not yet produced an accepted live result. The application continues to use
its existing local fallback when provider calls fail or generated output does
not pass validation.
