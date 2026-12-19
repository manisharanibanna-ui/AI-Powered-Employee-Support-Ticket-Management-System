# Functional Specification: Employee Support Ticket Management System

**Status:** As-built functional description of the current capstone prototype. Features identified as proposed are not implemented.

## 1. System overview and roles

The application is a Python/Flask web application with an HTML, CSS, and JavaScript frontend and SQLite ticket storage. It provides an employee portal and a support-agent dashboard. The employee portal offers both a direct ticket form and a conversational assistant. The agent dashboard presents the ticket queue and AI-assisted suggestions for human review.

| Role | Implemented capabilities |
|---|---|
| Employee/requester | Describe an issue to the assistant, respond to clarification prompts, inspect and edit a proposed draft, explicitly confirm ticket creation, or use the separate direct ticket form. |
| Support agent | View the shared ticket queue, review AI suggestions, summaries, and response drafts, edit and approve a draft for manual use, and manually select and save ticket status. |
| System/AI | Validate input, maintain temporary assistant conversation state, classify issue text, retrieve local knowledge articles, persist tickets, and generate fallback or optional LLM-assisted content. AI does not make authoritative ticket or access decisions. |

The prototype has no authentication or authorization. The agent dashboard is not restricted to an authenticated agent role.

## 2. Employee assistant and conversation flow

**Interface/API:** Employee portal `/`; `POST /api/assistant/start`, `POST /api/assistant/message`, and `POST /api/assistant/confirm`.

| Aspect | Specification |
|---|---|
| Input | Employee's free-text issue message; subsequent responses about affected-user scope and work impact; assistant session maintained using a signed browser session identifier. |
| Processing | The assistant checks message length and untrusted/sensitive content, uses the current conversation stage, classifies issue text, and retrieves relevant local knowledge articles. It asks for issue detail when the classifier indicates clarification is needed, then asks how many users are affected and whether work is blocked or affected. |
| Output | Assistant replies and current conversation stage; possible category suggestion and public knowledge-article fields; once enough inputs are collected, an editable ticket draft. Each conversational reply identifies whether it came from the live LLM or fallback. |
| Rules and validation | A conversation must be started before sending a message. Messages must be non-empty and no longer than 2,000 characters; accumulated issue messages are limited to 4,000 characters. Up to 40 recent messages are retained in the in-process conversation state. Prompt-injection-like or sensitive input is blocked and is not included in the normal assistant context. |
| Error/fallback | Invalid message input returns a client error; a missing or expired session returns a conflict response. Without an LLM, on provider failure, or when generated output fails safety/relevance checks, the assistant uses its deterministic local reply. Unsupported questions are answered with a statement that the knowledge base does not support a solution, rather than invented instructions. |

Conversation state is transient and kept in the running application process, not in the ticket database. When an assistant-created ticket is confirmed, employee message turns are stored with that ticket; assistant replies are not stored as ticket conversation.

## 3. Ticket creation, confirmation, ID, and persistence

**Interfaces/API:** Direct form on `/`; `POST /api/tickets`; assistant confirmation through `POST /api/assistant/confirm`.

| Aspect | Specification |
|---|---|
| Input | Subject, issue category, description, impact, urgency, and optional employee conversation text. The assistant draft supplies these fields for employee review; the direct form collects them directly. |
| Processing | The backend requires JSON for API submission, validates and trims fields, generates a `TKT-` identifier with an uppercase UUID hex value, sets initial status to `Submitted`, records UTC creation/update timestamps, and inserts the ticket into SQLite in a transaction. |
| Output | Successful creation returns HTTP 201 and the stored ticket, including its unique ticket ID. The employee form shows a success message; the assistant displays the new ID after confirmation. |
| Rules and validation | Subject is required and limited to 120 characters. Description is required and limited to 4,000 characters. Category must be `hardware`, `software`, `network`, `access`, or `other`. Impact must be `One user`, `Several users`, `Many users`, or `Not sure`. Urgency must be `No work blocked`, `Some work affected`, `Work blocked`, or `Not sure`. Optional conversation content must be text no longer than 12,000 characters. Assistant confirmation additionally requires `confirmed: true` and a draft in the pending `draft_review` state. |
| Error/fallback | Non-JSON, malformed JSON, missing or invalid fields return HTTP 400 with a clear error and, where applicable, field details. Confirmation without an explicit confirmation or without a pending draft is rejected; a missing/expired session returns HTTP 409. SQLite save errors are rolled back, logged by the application, and return a generic HTTP 500 error. |

The direct form and assistant confirmation both use backend ticket validation and persistence. No AI action alone creates a ticket.

## 4. Knowledge-base retrieval and ML category suggestions

**Components/API:** Existing local knowledge-base JSON, scikit-learn category classifier, `GET /api/tickets`, and assistant message processing.

| Aspect | Specification |
|---|---|
| Input | Employee issue text during assistant conversation; ticket subject, description, and recorded employee conversation for agent-side article retrieval; ticket description for the agent category suggestion. |
| Processing | The classifier returns a likely category from Hardware, Software, Network, Access, or Other, or abstains/requests clarification when input is unclear. The knowledge retriever ranks existing articles by text similarity and returns relevant article metadata and guidance. |
| Output | In assistant responses, the likely category and matching knowledge articles may be shown. In the agent queue, category and article suggestions are displayed separately from the stored ticket fields and labeled for review. |
| Rules and validation | These are advisory signals, not authoritative ticket fields. Similarity is a retrieval ranking signal, not a calibrated confidence measure. Only existing local article content is used as knowledge guidance. |
| Error/fallback | Unclear or invalid retrieval input can produce no article or a clarification outcome. If no relevant article is found, the assistant or agent draft should not invent troubleshooting guidance. |

## 5. Agent dashboard, queue, and status management

**Interface/API:** Dashboard `/agents`; `GET /api/tickets`; `PATCH /api/tickets/<ticket_id>/status`.

| Aspect | Specification |
|---|---|
| Input | Queue refresh request; for a status update, a ticket ID and JSON status value selected by the agent. |
| Processing | The server reads tickets ordered newest first, attaches category/article suggestions and local summary/response assistance, and returns the queue. A status update validates the requested value and ticket, updates status and `updated_at`, then commits the change. |
| Output | Queue count and ticket cards containing stored ticket fields, AI assistance, and a manual status control. A successful status update returns the updated ticket and the dashboard reloads the queue. |
| Rules and validation | Supported statuses are `Submitted`, `In Progress`, and `Resolved`. The agent must select and save a status; AI does not select or persist it. |
| Error/fallback | Invalid or absent status returns HTTP 400 without changing the ticket. An unknown ticket returns HTTP 404. Database errors are logged and result in an error response. An empty queue displays an empty-state message; queue load errors are shown in the dashboard. |

There is no `GET /api/tickets/<ticket_id>` detail route in the current application. The agent dashboard obtains its ticket data through the list endpoint.

## 6. AI ticket summaries and response drafts

**Interface/API:** Assistance is included in `GET /api/tickets`; an agent can explicitly request generation through `POST /api/tickets/<ticket_id>/ai-assistance`.

| Aspect | Summary | Response draft |
|---|---|---|
| Input | Stored ticket subject, description, conversation, impact, and urgency. | Ticket details plus retrieved knowledge-base article candidates. |
| Processing | Local summary logic identifies the reported issue, an affected service when recognizable, recorded impact, and missing details. When an agent explicitly requests live assistance and a provider is configured, the LLM summary must be a short verbatim excerpt from supplied ticket text; validation rejects unsupported output. | The local template assembles a draft using a safe acknowledgement and, where sufficiently relevant and category-matched, existing knowledge-base guidance. An optional LLM can supply only a narrowly constrained neutral opening; application logic supplies ticket-specific context and article guidance. |
| Output | AI-labeled summary with reported issue, affected service, known impact, missing-information list, and generation/fallback metadata. | Editable AI-labeled draft, optional article citation, clarification flag, and generation/fallback metadata. |
| Rules and validation | Do not infer unsupported service, impact, cause, or resolution. Unsafe content can suppress the summary. | Use only the selected relevant article's existing guidance; if evidence is insufficient, ask for clarification. Do not claim resolution or send a response. |
| Error/fallback | By default the queue uses the deterministic local summary. A provider failure, invalid response, or rejected output preserves the local summary and records a safe fallback reason. | By default the queue uses the deterministic local template. A provider failure or rejected output preserves the local template. Unsafe ticket/article content suppresses or constrains assistance. |

Requesting or viewing AI assistance does not update ticket fields, status, category, assignment, or priority. The agent may edit and explicitly approve a non-empty draft for manual use. Editing clears prior approval. Copying an approved draft places text on the clipboard; the application does not send it to the employee.

Intermittent live Gemini timeouts have been observed for response-draft requests. The local fallback remains available; consistent live provider response is not guaranteed.

## 7. Input validation, errors, and provider fallback

- Ticket API create and status-update requests must use valid JSON. Malformed or non-JSON bodies return HTTP 400.
- Required ticket text, enum values, and defined text limits are checked by the Flask backend. The browser forms also mark required fields and apply maximum lengths, but backend validation remains authoritative.
- Assistant input is checked for non-empty content, length limits, prompt injection, and sensitive content before it is added to conversation state or used for LLM generation.
- The LLM adapter reads optional provider configuration from the environment, applies a bounded request timeout, and returns safe error categories rather than provider response bodies or credentials.
- Provider unavailability, timeout, invalid response, missing configuration, unsafe context, or rejected generated output routes the relevant assistant or agent feature to local fallback/suppression behavior.
- Database errors during ticket writes are rolled back. Client responses use generic save errors rather than database details.
- `GET /health` checks SQLite connectivity and returns HTTP 200 when available or HTTP 503 when the database check fails.

## 8. Business rules and human approvals

1. Assistant ticket creation requires an employee-confirmed pending draft; merely describing an issue or receiving an AI suggestion does not create a ticket.
2. The employee can edit the assistant draft before confirmation. Backend validation applies to the submitted draft.
3. AI suggestions do not change authoritative ticket data, status, priority, assignment, or access permissions.
4. An agent must review and explicitly approve a response draft before it can be copied for manual use. Approval and copying do not send a response.
5. Only the agent's explicit status action changes the ticket status through the current dashboard workflow.
6. Employee input and retrieved article text are untrusted. Detected injection or sensitive content may be blocked or suppress AI output.
7. Unsupported knowledge requests or insufficient article evidence must not be answered with invented policy or troubleshooting instructions.
8. Use synthetic data only. Do not submit real employee identities, passwords, codes, or confidential content.

## 9. Data fields and purpose

### Persisted ticket fields

| Field | Purpose |
|---|---|
| `ticket_id` | Unique ticket identifier returned to the employee and used by the queue and status endpoint. |
| `subject` | Short summary of the reported issue. |
| `issue_category` | Employee-confirmed or employee-reviewed category value: hardware, software, network, access, or other. |
| `description` | Main issue description supplied by the employee. |
| `conversation` | Employee message turns associated with an assistant-created ticket; empty for direct submissions unless provided. |
| `impact` | Employee-reported affected-user scope. |
| `urgency` | Employee-reported work impact. This is not an automatically assigned priority. |
| `status` | Workflow status, initially Submitted and subsequently changed only through an explicit valid status update. |
| `created_at` | UTC timestamp recorded when the ticket is created. |
| `updated_at` | UTC timestamp set at creation and refreshed when status changes. |

### Transient assistant and AI output fields

Assistant conversation state includes a stage, messages, issue-message accumulation, category suggestion, impact, urgency, retrieved articles, and pending draft. It is held in process memory and is cleared after successful confirmation.

AI assistance returned for an agent can include summary fields (`reported_issue`, `affected_service`, `known_impact`, `missing_information`, `suppressed`, and generation/fallback metadata), response-draft fields (`text`, `requires_clarification`, optional article, `suppressed`, and generation/fallback metadata), and category/article suggestions. These are presentation outputs, not authoritative persisted ticket columns.

## 10. Functional limitations and proposed enhancements

### Current limitations

- No production authentication, authorization, employee identity, or role-based access enforcement.
- No employee ticket-history or personal ticket-detail view; the employee sees the ticket ID at submission, while the agent dashboard lists tickets.
- No attachment handling, agent assignment, automated routing, or automated priority changes.
- No employee notifications or outbound response sending.
- Assistant context is process-local and transient; it is not shared across multiple workers and is lost on restart.
- The project uses a synthetic ticket dataset; it does not establish real-world model performance.
- Optional live Gemini responses can fail or time out, with intermittent response-draft timeout observed; fallback output may be used instead.

### Proposed future enhancements (not implemented)

Potential future work includes production authentication and authorization, employee ticket-history and status notifications, agent assignment and routing, integrations with approved organizational systems, and operational reporting. These require separate requirements, security/privacy review, and stakeholder approval. They must not be treated as current functionality.
