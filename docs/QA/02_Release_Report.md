# Capstone Release Report

## Project and repository identification

- **Project:** AI-Powered Employee Support Ticket Management System
- **Repository:** [manisharanibanna-ui/AI-Powered-Employee-Support-Ticket-Management-System](https://github.com/manisharanibanna-ui/AI-Powered-Employee-Support-Ticket-Management-System)
- **Purpose:** Integrated capstone prototype for QA Automation, Business Analysis, and AI/ML GenAI.
- **Status:** Capstone prototype; not a production release.

The repository contains a Flask and SQLite application for employee ticket submission and a support-agent dashboard. It includes a conversational employee assistant, advisory ML category suggestions, local knowledge-base retrieval, ticket summaries, editable response drafts, optional Gemini-compatible integration, and local fallback behavior.

## Verification results

### Automated test suites

The latest recorded local regression verification reported:

- **Python:** 60 tests passed.
- **JavaScript:** 4 tests passed.

These are recorded existing results. This report does not claim that the suites were rerun as part of this release-report creation.

The complete suite commands recorded in the repository are:

```powershell
python -m unittest discover -s tests -v
node --test
```

Relevant test evidence:

- `tests/test_app.py`
- `tests/test_assistant.py`
- `tests/test_ai.py`
- `tests/test_agent_assistance.py`
- `tests/test_llm.py`
- `tests/test_llm_features.py`
- `tests/test_llm_integration.py`
- `tests/agent_dashboard.test.js`

### GitHub Actions

The existing GitHub Actions `Tests` workflow successfully completed run **#1** on `main` at commit **`c6defc0`**.

Workflow configuration:

- `.github/workflows/ci.yml`
- Python tests run with `python -m unittest discover -s tests -v`
- JavaScript tests run with `node --test`

The workflow evidence is documented in `screenshots/07_GitHub_CI_Success.png`.

### Manual browser verification

The implemented browser workflow was manually verified using synthetic data. This verification did not use an automated Playwright suite; no Playwright suite is present in the repository.

Relevant screenshots:

- `screenshots/01_Employee_AI_Assistant.png`
- `screenshots/02_Ticket_Confirmation.png`
- `screenshots/03_Agent_AI_Assistance.png`
- `screenshots/04_Agent_Status_Update.png`

### Synthetic classifier evaluation

The baseline classifier was evaluated on a synthetic held-out set:

- **Overall accuracy:** 99%
- **Macro-average F1:** 0.990
- **Evaluation set:** 100 held-out synthetic tickets
- **Full dataset:** 500 synthetic records across five categories

These results describe the controlled synthetic evaluation only. They are not evidence of real-world classification accuracy or operational performance.

Detailed evidence is recorded in:

- `docs/AIML/03_Baseline_Classifier_Evaluation.md`
- `docs/AIML/02_Dataset_Quality_Report.md`

## Gemini live-check evidence

Limited live Gemini checks used synthetic content:

- The minimal Gemini connection check succeeded and returned `Gemini connection successful.` in 3,236 ms.
- One employee-assistant live check produced accepted live output. Its latency was not recorded.
- One ticket-summary live check produced accepted live output in 5,218 ms.
- The controlled live agent response-draft check timed out after 30,539 ms and no provider response text was received.
- The response-draft path used fallback output when the live check timed out.

The live checks are isolated evidence. They do not establish provider quality, availability, reliability, cost, or production latency. The employee-assistant and ticket-summary live checks passed, but the response-draft live check did not; no claim is made that all three live features passed.

Automated LLM feature tests use mocked provider responses and do not require a live Gemini API key.

Relevant evidence:

- `docs/AIML/06_LLM_Integration.md`
- `docs/AIML/07_LLM_Feature_Integration_Testing.md`
- `README.md`

## AI and human-control summary

The implemented system provides the following advisory and review controls:

- Employees can describe issues and receive clarification and knowledge-base suggestions.
- Employees review and explicitly confirm ticket creation.
- ML category suggestions, ticket summaries, knowledge references, and response drafts are shown to the support agent.
- Agents review and can edit response drafts.
- The application does not send agent responses automatically.
- The application does not create tickets, change authoritative ticket status, or perform external actions as an autonomous AI action.
- Manual agent status updates remain required.

## Known limitations

- This is a capstone prototype, not a production release.
- Production authentication and authorization are not implemented.
- The agent dashboard and prototype service are not production security controls.
- No real employee data was used.
- Formal stakeholder UAT and sign-off have not been completed.
- Browser validation was manual; no Playwright test suite exists.
- The synthetic dataset cannot establish real-world model quality or operational demand.
- Live Gemini availability and response-draft reliability are not established.
- Intermittent response-draft timeouts may occur, and fallback behavior is available.
- API token usage and cost measurements are not available.
- Formal business baselines, measured time savings, cost savings, service improvements, and stakeholder approvals do not exist.
- Production deployment, notification delivery, ticket assignment/routing, and automated response sending are not implemented.

## Repository-relative evidence

- `README.md` - setup, run commands, implemented behavior, and prototype boundaries.
- `docs/QA/01_Test_Plan.md` - consolidated testing scope and verified local regression evidence.
- `docs/AIML/03_Baseline_Classifier_Evaluation.md` - synthetic classification metrics.
- `docs/AIML/06_LLM_Integration.md` - Gemini provider integration and connection verification.
- `docs/AIML/07_LLM_Feature_Integration_Testing.md` - mocked feature coverage and limited live Gemini checks.
- `docs/BA/01_Project_Charter.md` - implemented scope, limitations, and future scope.
- `docs/BA/04_Functional_Specification.md` - implemented functions and fallback behavior.
- `docs/BA/06_User_Acceptance_Testing.md` - technical verification and pending formal UAT.
- `docs/BA/07_KPI_and_Value_Measurement.md` - measured synthetic evidence and unavailable business baselines.
- `.github/workflows/ci.yml` - GitHub Actions Python and JavaScript test configuration.
- `screenshots/05_Python_Test_Results.png` - Python test-result evidence.
- `screenshots/06_JavaScript_Test_Results.png` - JavaScript test-result evidence.
- `screenshots/07_GitHub_CI_Success.png` - GitHub Actions success evidence.
