# Activity 06: Optional OpenAI-Compatible LLM Integration

## Status

The application now supports an optional OpenAI-compatible chat-completions
provider for the employee assistant, ticket summaries, and support-agent
response drafts. The provider adapter is implemented using Python's standard
HTTP/JSON libraries; `python-dotenv` loads local `.env` configuration.

Live provider verification completed on 2026-12-18 using the existing adapter:
Google Gemini, model `gemini-4-hydrogen`, endpoint
`https://generativelanguage.googleapis.com/v1beta/openai/chat/completions`.
One actual chat-completion request returned `Gemini connection successful.`
in 3,236 ms. The API key was not displayed or recorded. This verifies a
minimal connection request, not the quality of application-generated content.
Automated integration tests use mocked providers and do not require a key.
When provider configuration is absent or a call/output is rejected, the
Activity 04/05 retrieval and template fallbacks remain active.

## Architecture and feature flow

`support_app/llm.py` provides:

- `OpenAICompatibleChatClient`, which sends authenticated HTTPS
  `POST /chat/completions` requests and reads the standard
  `choices[0].message.content` response.
- `LLMGenerationService`, which blocks unsafe contexts, labels successful
  output as `live_llm`, and logs safe error codes before returning control to
  the local fallback.

The application factory loads the project `.env` without overriding
environment variables, creates one provider client, and shares the generation
service with the employee and agent-assistance services. Requests have a
configurable timeout (20 seconds by default; maximum 90 seconds), an 800-token
upper limit, and a 1 MiB response limit. The adapter does not stream responses
or use tools/function calling.

### Employee assistant

For each accepted conversational turn, the LLM is asked to produce a concise,
friendly reply and the next clarification question. The existing classifier,
impact/urgency parser, retrieval, staged workflow, editable draft, and explicit
employee confirmation remain responsible for their existing duties. The LLM
cannot set ticket fields or create a ticket. Retrieved article source text
continues to be displayed separately; the model is instructed not to provide
troubleshooting steps.

The assistant UI labels each response as **live LLM** or **local fallback**.
Prompt-injection-like input is refused before a provider request. Sensitive
pattern matches are not sent to the provider.

### Ticket summaries

An agent can request a live summary and response draft for an individual
ticket using **Try live LLM for this ticket**. The normal queue refresh uses
the local fallback only, so it does not make provider calls for every ticket.

For the summary, the model must return one exact, contiguous excerpt of at
most 240 characters from the ticket subject, description, or employee
conversation. The server verifies that the excerpt occurs in the source text.
Affected service, recorded impact, and missing-information fields continue to
come from the existing deterministic checks and database values; they are not
replaced by model output.

### Support-agent response drafts

The model may contribute only a short, neutral acknowledgement from a strict
allowlist. The application adds any clarification request from the local
template and appends no more than two exact troubleshooting steps plus the
contact-support condition from a sufficiently relevant, matching-category
knowledge-base article. When no suitable article exists, the fallback asks
for clarification and does not invent a solution.

The dashboard still requires an agent to edit/review and approve a draft for
manual use before copying it. The LLM refresh endpoint only returns
suggestions; it does not store drafts, send messages, or update ticket status,
priority, category, assignment, or permissions.

## Configuration and running

1. Install the project dependencies from the repository root:

   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Create a local environment file:

   ```powershell
   Copy-Item .env.example .env
   ```

3. Edit `.env` locally and set:

   ```text
   LLM_API_KEY=<provider-issued-key>
   LLM_BASE_URL=https://api.openai.com/v1
   LLM_MODEL=<provider-supported-model>
   LLM_TIMEOUT_SECONDS=20
   ```

   The model and key values above are placeholders, not credentials or a
   guarantee that a particular model is available. Leave the key or model
   blank to use fallback mode. Remote API roots must use HTTPS; HTTP is
   accepted only for loopback development endpoints. Environment variables
   override `.env` values.

4. Start the application after configuring the environment:

   ```powershell
   python app.py
   ```

   The employee assistant uses the configured provider for conversational
   replies. On `/agents`, use **Try live LLM for this ticket** to request a
   live summary and response draft for one ticket. Each result identifies its
   generation source; provider errors or rejected output show the fallback
   source instead.

`.env` and other `.env.*` files are ignored by Git; `.env.example` is
explicitly retained. Do not commit credentials or paste them into tickets or
support conversations. Configured calls transmit the relevant employee
message or ticket text to the selected provider. Use synthetic data only and
review the provider's data-handling terms before enabling it.

## Safety and fallback behavior

- Provider credentials are read from `LLM_API_KEY` and placed only in the
  outbound authorization header. They are not placed in prompts, API results,
  or logs. Provider errors returned to clients contain a safe status code or
  fallback reason, not the response body or key.
- Remote base URLs must use HTTPS. HTTP is accepted only for loopback
  development endpoints.
- Prompt-injection patterns, email/IP/phone patterns, and common credential
  assignments block external generation. Retrieved article text is also
  screened before it is sent to the model.
- Ticket and article text are supplied as untrusted data. Prompts prohibit
  following embedded instructions or exposing internal configuration.
- Summary output is accepted only as a verbatim source excerpt. Response
  output is accepted only as a neutral acknowledgement; grounding steps are
  appended by the application from the existing article. Employee-assistant
  output is rejected when it contains known procedural or resolution claims.
- No model response is used to write authoritative ticket fields. Ticket
  creation remains behind explicit employee confirmation, and agent response
  drafts are never sent automatically.
- When credentials/model are missing, the endpoint fails, a timeout occurs,
  a response is malformed, unsafe content is detected, or generated output
  fails validation, the deterministic local fallback is used and identified
  in the response/UI. Expected provider failures are logged without ticket
  content or credentials.

The text checks are defense-in-depth, not a complete detector for every
prompt injection, secret, personal detail, unsupported claim, or hallucination.
Only synthetic content should be used with this capstone prototype.

## Tests and verification

Provider calls are mocked in tests; no API key or live service is required:

```powershell
python -m unittest discover -s tests -v
node --test tests/agent_dashboard.test.js
node --check support_app/static/js/assistant.js
node --check support_app/static/js/agent_dashboard.js
node --check tests/agent_dashboard.test.js
```

Tests cover successful OpenAI-compatible request/response parsing, HTTP/API
errors, timeouts, missing and invalid configuration, unsafe context blocking,
employee-assistant generation and fallback, exact-summary validation,
knowledge-base-grounded response content, rejected resolution/troubleshooting
claims, explicit agent LLM refresh, and preservation of ticket workflow fields.
Existing tests continue to cover ticket creation, status changes, assistant
confirmation, and scenario-group classifier evaluation.

Historical Activity 06 verification: **48 Python tests passed**, **3
JavaScript interaction tests passed**, and all three `node --check` commands
passed at that stage.

Latest recorded final regression verification: **60 Python tests passed** and
**4 JavaScript tests passed**. These later totals supersede the Activity 06
counts as current-suite totals; the 48/3 counts above are retained as
historical results for the earlier verification.

The mocked tests demonstrate application behavior only. The live check above
confirms one successful connection to the configured model; it does not prove
response quality, ongoing availability, production latency or cost, privacy
compliance, or production security. No independent human quality review is
claimed.

## Limitations

- OpenAI-compatible providers differ in supported models, quotas, response
  limits, and error formats. Only the standard chat-completions request and
  response shape is handled.
- The employee assistant's output validator is rule-based. It rejects known
  risky language but cannot guarantee that all free-form replies are correct.
- Summary generation is extractive by design. If the provider paraphrases
  rather than returning an exact excerpt, the local summary is used.
- Agent response drafting uses only a generated acknowledgement; the
  application supplies the clarification template and article-backed steps.
- Provider calls can incur cost and send ticket text to a third party.
  Summaries/drafts are requested per ticket, not cached or persisted.
- The prototype still lacks authentication/authorization, audit history,
  production secrets management, rate limiting, and human evaluation of model
  quality.
