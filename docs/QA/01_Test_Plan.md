# QA Test Plan

## 1. Project and testing objectives

The project is a Flask and SQLite employee IT support ticket prototype with an
employee assistant, a support-agent dashboard, ML category suggestions, local
knowledge-base retrieval, and optional Gemini-backed assistance.

Testing objectives are to verify that:

- Employee ticket submission, explicit confirmation, ticket persistence, and
  support-agent workflow behave as intended.
- API inputs and status changes are validated, and failures are surfaced safely.
- AI/ML suggestions and generated content remain advisory, grounded where
  applicable, and subject to human review.
- Prompt injection, sensitive input, and provider failures are handled without
  exposing credentials or bypassing human controls.
- The automated regression suites can run without real employee data or a live
  LLM credential.

This plan describes existing coverage and the documented latest regression
results. It does not claim formal business-user acceptance or production
readiness.

## 2. Testing scope

### In scope

- Employee assistant conversations, clarification, knowledge-base suggestions,
  ticket draft confirmation, and ticket creation.
- Ticket validation, persistence, unique IDs, agent queue display, AI
  suggestions, and manual ticket status changes.
- ML category classification, abstention, and knowledge-base retrieval.
- AI summaries, response drafts, provider adapter behavior, mocked LLM
  integration, output rejection, and local fallback.
- Security controls represented in tests, including prompt-injection
  suppression, sensitive-content blocking, and prevention of credential or
  provider-error leakage.
- The Python and JavaScript test suites run by GitHub Actions.

### Out of scope

- Formal employee or support-agent UAT and stakeholder sign-off; neither is
  recorded as completed.
- Automated end-to-end browser testing with Playwright; no Playwright suite is
  present.
- Production authentication/authorization, penetration testing or security
  certification, load or performance testing, accessibility certification,
  and production availability or cost measurement.
- Treating synthetic-data or mocked-provider results as real-world model
  quality or business outcomes.

## 3. Testing types and existing coverage

| Type | Approach and existing evidence |
|---|---|
| Functional testing | Python unit and workflow tests cover employee conversation, clarification, safe knowledge-base answers, draft editing and confirmation, ticket creation, persistence, agent assistance, and status updates. See [`test_assistant.py`](../../tests/test_assistant.py), [`test_app.py`](../../tests/test_app.py), [`test_agent_assistance.py`](../../tests/test_agent_assistance.py), and [`test_ai.py`](../../tests/test_ai.py). |
| API testing | Flask's test client exercises health, ticket creation, assistant and agent-assistance behavior, and ticket status endpoints. Tests include malformed/non-JSON requests, missing or invalid fields, unknown tickets, rejected status values, and persistence. See [`test_app.py`](../../tests/test_app.py) and [`test_assistant.py`](../../tests/test_assistant.py). |
| UI automation testing | [`agent_dashboard.test.js`](../../tests/agent_dashboard.test.js) uses Node's built-in test runner and a simulated DOM to check draft editing/approval/copy behavior, suppression controls, explicit live-assistance requests, and manual status updates. This is JavaScript interaction testing, not browser automation. The browser workflow was manually verified; no automated Playwright test suite is present. |
| Integration testing | Flask routes, temporary SQLite databases, the classifier/retriever, and mocked LLM clients are exercised together. See [`test_llm_features.py`](../../tests/test_llm_features.py), [`test_llm_integration.py`](../../tests/test_llm_integration.py), [`test_app.py`](../../tests/test_app.py), and [`test_assistant.py`](../../tests/test_assistant.py). |
| Regression testing | Run the complete Python and JavaScript suites. The GitHub Actions workflow runs both on pushes, pull requests, and manual dispatch. Latest recorded full regression results are listed in Section 6. See [`ci.yml`](../../.github/workflows/ci.yml). |
| AI/LLM testing | [`test_ai.py`](../../tests/test_ai.py) covers classifier behavior, abstention, and retrieval. [`test_llm.py`](../../tests/test_llm.py), [`test_llm_features.py`](../../tests/test_llm_features.py), and [`test_llm_integration.py`](../../tests/test_llm_integration.py) cover mocked provider requests, generated-feature workflows, validation, and fallback. Mocked tests passed; the live Gemini response-draft verification timed out, and fallback is available. |
| Security testing | Existing tests exercise prompt-injection and sensitive-content blocking, unsafe-output rejection, fallback behavior, and prevention of provider details or key canaries in logs. Relevant coverage is in [`test_assistant.py`](../../tests/test_assistant.py), [`test_agent_assistance.py`](../../tests/test_agent_assistance.py), [`test_llm.py`](../../tests/test_llm.py), [`test_llm_features.py`](../../tests/test_llm_features.py), and [`test_llm_integration.py`](../../tests/test_llm_integration.py). This is test coverage, not a security certification. |

## 4. Test environment, tools, and data

- **CI environment:** GitHub Actions on `ubuntu-latest`, Python 3.12, and
  Node.js 20, as configured in the existing workflow.
- **Python test runner:** `unittest` with Flask's test client. Tests that need
  a database use temporary SQLite files and clean them up.
- **JavaScript test runner:** Node.js built-in `node:test`.
- **Dependencies:** Installed in CI from `requirements.txt`; the workflow does
  not install browser automation tooling.
- **Test data:** Synthetic ticket content and the project's synthetic Activity
  02 dataset and local knowledge base. No real employee information is required.
- **LLM isolation:** LLM feature tests inject mocked clients or simulate
  provider failures. Automated tests do not require a live Gemini API key or
  make a live Gemini request.
- **Local commands:**

  ```powershell
  python -m unittest discover -s tests -v
  node --test
  ```

The repository's test setup and commands are also summarized in the
[README](../../README.md).

## 5. Test approach

1. Use isolated synthetic inputs and temporary databases for repeatable
   workflow and API checks.
2. Verify both expected outcomes and relevant rejection/fallback paths,
   including invalid requests, unsafe content, provider errors, and explicit
   confirmation requirements.
3. Use mocked LLM responses for deterministic application-level testing;
   treat limited live-provider checks separately from the automated suite.
4. Run both complete test commands after relevant changes. The CI workflow
   installs dependencies and runs the same Python and JavaScript suite
   commands.
5. Record failures with the test name, environment, expected and actual
   behavior, and sanitized evidence. Reproduce and triage before changing
   implementation or tests; do not weaken a security check merely to make a
   test pass.

For detailed workflow evidence, see the
[UAT record](../BA/06_User_Acceptance_Testing.md) and
[LLM feature integration testing](../AIML/07_LLM_Feature_Integration_Testing.md).
The UAT document distinguishes automated/browser verification from pending
formal business-user acceptance.

## 6. Latest verified test results

The latest recorded complete regression run reported:

- **Python:** 60 tests passed.
- **JavaScript:** 4 tests passed.

These are recorded results, not a fresh test run for this document. Historical
activity-specific test totals in the AIML documents refer to earlier runs and
should not be confused with these latest full-suite totals.

### UI verification limitation

The browser workflow was manually verified. The JavaScript dashboard tests use
a simulated DOM; no automated Playwright test suite is present. Manual browser
verification is not formal business-user UAT.

### AI/LLM verification limitation

Mocked LLM tests passed and verify application behavior under controlled
responses and simulated failures. A limited live Gemini response-draft
verification timed out; the application fallback is available. This does not
establish consistent live-provider availability or response quality. See the
[recorded live checks](../AIML/07_LLM_Feature_Integration_Testing.md).

## 7. Entry and exit criteria

### Entry criteria

- The application source and test dependencies are available.
- The test environment is configured with a disposable SQLite database where
  required by the tests.
- Synthetic data and mocked LLM clients are used for automated checks.
- Tests can be run without `.env`, a Gemini API key, or real employee data.

### Exit criteria

- Both complete regression commands finish successfully for the tested
  revision, or failures are documented and triaged.
- Failed or blocked tests have a reproducible record and disposition.
- Relevant unsafe-input, validation, human-confirmation, status-control, and
  fallback checks pass for the change under test.
- Known limitations and any unverified behavior are stated explicitly; passing
  automated tests are not presented as formal UAT or production approval.

## 8. Defect handling and known limitations

### Defect handling

For a discovered defect, record the affected test or workflow, reproducible
steps, expected and observed behavior, environment, and sanitized logs or
screenshots when available. Triage its impact, correct the root cause without
weakening existing safeguards, rerun the focused test, and run the complete
regression suites when appropriate. Keep unresolved issues and their impact
visible; do not report a failed or unexecuted check as passed.

### Known limitations

- The prototype has no production authentication or authorization.
- The test dataset is synthetic and cannot establish real-world model
  performance.
- There is no automated Playwright browser suite; the browser workflow was
  manually verified.
- Formal business-user UAT and sign-off have not been performed.
- Live Gemini response-draft verification timed out; fallback is available,
  but consistent live response-draft availability has not been established.
- Automated test results do not establish production security, performance,
  accessibility, availability, cost, or business benefits.
