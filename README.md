# Employee Support Ticket Management System

A Flask and SQLite prototype for submitting synthetic IT support tickets, managing their workflow, and presenting AI-assisted suggestions for agent review. An optional OpenAI-compatible provider can be configured; the local fallback remains available. The prototype does not implement authentication, employee identity, or notifications.

## Requirements

- Python 3.10 or newer
- Dependencies listed in `requirements.txt`

Flask provides the web application. Scikit-learn provides the TF-IDF/logistic-regression baseline and article similarity ranking; its numerical dependencies are installed transitively. SQLite access, JSON handling, and tests use Python's standard library.

## Set up on Windows PowerShell

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell prevents environment activation, run the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run the application

```powershell
python app.py
```

Open the employee portal at <http://127.0.0.1:5000/> and the support-agent dashboard at <http://127.0.0.1:5000/agents>. The health endpoint is <http://127.0.0.1:5000/health>.

The SQLite database is created automatically at `instance/tickets.sqlite3` on first run. Set `TICKET_DATABASE` before starting the application to use another database path.

On the employee portal, use the support assistant to describe an IT issue and answer its follow-up questions. When configured, it may use the optional LLM for conversational replies; otherwise it uses the local fallback. The assistant can show content from matching local knowledge-base articles or state that no relevant article was found. Review and edit the proposed ticket before choosing **Confirm and submit ticket**; until then no ticket is created. The existing direct ticket form remains available.

## Optional OpenAI-compatible LLM

The application works without an API key and uses its local fallback by
default. To configure an OpenAI-compatible chat-completions provider:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set `LLM_API_KEY`, `LLM_MODEL`, and, if needed,
`LLM_BASE_URL`. The base URL is the provider's API root (for example,
`https://api.openai.com/v1`); the application appends
`/chat/completions`. `LLM_TIMEOUT_SECONDS` defaults to 20 and may be set up to
90. The application loads `.env` at startup; process environment variables
take precedence. `.env` is ignored by Git while `.env.example` is retained as
a safe template.

The employee assistant uses the provider during a conversation when
configured. The agent dashboard continues to show local output immediately;
choose **Try live LLM for this ticket** to request a live summary and response
draft for one ticket. Each result is labeled as live LLM or local fallback.
Provider errors, rejected output, or unsafe input use the local fallback.

Configured provider calls send the relevant employee message or ticket text
and, for response drafts, the selected knowledge-base content to that
provider. Use synthetic data only and review the provider's data-handling
terms. API keys are read from environment configuration and are never
displayed in the application or included in prompts. A minimal live Gemini
chat-completion connection was verified on 2026-12-18; this does not verify
application output quality or consistent availability. Controlled feature
checks accepted live assistant and summary outputs, but the live response-draft
check timed out and used fallback. Automated feature behavior is also tested
with mocks.

## Run automated tests

```powershell
python -m unittest discover -s tests -v
node --test
```

Ticket-workflow tests use temporary SQLite databases and synthetic sample tickets. AI tests read the existing Activity 02 CSV and knowledge base but never modify them. The suite uses mocked LLM responses and does not require `.env`, Gemini credentials, or other provider secrets.

## Baseline AI and employee assistant

The support-agent queue displays a ticket-category suggestion from a TF-IDF/logistic-regression model trained from the synthetic Activity 02 CSV at application startup. The employee assistant reuses that classifier and retrieves content from the existing knowledge base using TF-IDF text similarity. Activity 06 adds an optional OpenAI-compatible LLM for employee replies, ticket summaries, and agent response drafts. When the provider is not configured or a request fails safety or reliability checks, the existing local fallback remains available.

Run the reproducible evaluation separately:

```powershell
python scripts/evaluate_ticket_classifier.py
```

Category suggestions use a confidence/margin abstention rule. Retrieval similarity is a ranking signal, not calibrated confidence. Both are explicitly labeled for agent review; they never modify ticket fields or status.
The evaluation results and limitations are recorded in [03_Baseline_Classifier_Evaluation.md](./docs/AIML/03_Baseline_Classifier_Evaluation.md).

## AI/ML Activity 05: agent summaries and response drafts

The support-agent queue shows a structured summary of the reported issue,
recognized affected service, recorded impact, and information that may still
be missing. Assistant-created tickets retain the employee's message turns so
the summary can use that context; existing databases are migrated
automatically with an empty conversation value for older tickets.

The queue also provides an editable response draft. Troubleshooting text is
included only from a sufficiently relevant existing knowledge-base article
with a matching ticket category. When the ticket is unclear or no suitable
article is found, the draft suggests clarification instead of inventing a
fix. Agents must approve a draft for manual use and explicitly copy it; that
action does not send a message or update ticket fields.

These outputs use the deterministic template-based fallback unless an agent
explicitly requests a configured LLM. Prompt-injection-like text suppresses
unsafe generation for manual review. See
[05_AI_Summaries_and_Response_Drafts.md](./docs/AIML/05_AI_Summaries_and_Response_Drafts.md)
for the fallback behavior and
[06_LLM_Integration.md](./docs/AIML/06_LLM_Integration.md) for provider
configuration, safety controls, tests, and limitations.

## Prototype boundaries

- The employee form does not collect names, email addresses, or employee identifiers. Use synthetic content only and do not enter passwords or confidential information.
- Assistant conversation context is held in process memory for the current signed browser session and is not saved in SQLite. It is lost when the process restarts and is not shared across multiple server workers.
- Employee message turns from a confirmed assistant-created ticket are stored with that ticket for agent review; assistant messages are not persisted as ticket conversation.
- Ticket status changes are validated and persisted by the Flask backend.
- The agent dashboard has no authentication or authorization and is for local demonstration only. Do not expose this prototype to a public or production network.
- LLM integration is optional and is not active unless provider credentials and model configuration are supplied. Outbound response delivery, ticket assignment, priority calculation, notifications, authentication, and production security controls are not implemented.
