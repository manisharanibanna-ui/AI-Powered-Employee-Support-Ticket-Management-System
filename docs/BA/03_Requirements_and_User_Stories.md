# Requirements and User Stories

**Status:** As-built requirements for the current capstone prototype. Priorities describe the demonstrated prototype scope, not an approved organizational backlog.

## 1. Scope and evidence

This document records behavior present in the current Flask application and its automated tests. It does not imply production readiness or stakeholder approval. Test names in the traceability table identify coverage in the repository; their presence is not a claim about a new test run.

The employee assistant, direct ticket form, SQLite ticket storage, agent queue, category and knowledge-base suggestions, ticket summaries, response drafts, and manual status updates are implemented. The assistant creates tickets only after explicit employee confirmation. AI outputs are advisory and require human review.

## 2. Business requirements

| ID | Business requirement | Priority | Status |
|---|---|---|---|
| BR-01 | Provide employees with a consistent way to describe an IT issue and submit a support ticket. | Must Have | Implemented prototype |
| BR-02 | Require the employee to review and explicitly confirm an assistant-generated ticket before it is created. | Must Have | Implemented |
| BR-03 | Provide support agents with a queue for viewing submitted tickets and manually managing their status. | Must Have | Implemented |
| BR-04 | Provide AI-assisted categorization, knowledge retrieval, summaries, and response drafts as decision support for human review. | Should Have | Implemented |
| BR-05 | Keep ticket creation, persisted ticket fields, status changes, and response delivery under explicit application or human control rather than autonomous AI action. | Must Have | Implemented workflow controls; no response-delivery feature |

## 3. Functional requirements

| ID | Functional requirement | Priority | Status |
|---|---|---|---|
| FR-01 | The employee portal shall allow an employee to describe an IT issue to the conversational assistant. | Must Have | Implemented |
| FR-02 | The assistant shall retain context within the current support session and ask follow-up questions when required issue details are unclear or missing. | Must Have | Implemented |
| FR-03 | The assistant shall retrieve and display relevant existing knowledge-base content when available and avoid presenting unsupported answers as verified guidance. | Should Have | Implemented |
| FR-04 | The assistant shall prepare an editable ticket draft from the supplied issue, category suggestion, impact, and urgency information when the conversation reaches draft review. | Must Have | Implemented |
| FR-05 | The assistant confirmation workflow shall not create a ticket unless the employee explicitly confirms a pending draft. | Must Have | Implemented |
| FR-06 | The application shall validate required ticket fields, accept only supported category, impact, and urgency values, generate a unique ticket ID, and persist the ticket in SQLite. | Must Have | Implemented |
| FR-07 | The application shall also provide the existing direct employee ticket-submission form, separate from conversational clarification. | Should Have | Implemented |
| FR-08 | The support-agent dashboard shall list submitted tickets and display their stored ticket fields and status. | Must Have | Implemented |
| FR-09 | The agent queue shall display an ML category suggestion and relevant knowledge-base article suggestions for review without changing authoritative ticket fields. | Should Have | Implemented |
| FR-10 | The agent dashboard shall provide a ticket summary identifying reported issue, affected service, known impact, and missing information, using only supplied ticket information. | Should Have | Implemented |
| FR-11 | The agent dashboard shall provide an editable response draft grounded in relevant knowledge-base content or ask for clarification when evidence is insufficient. | Should Have | Implemented |
| FR-12 | An agent shall be able to explicitly approve a response draft for manual use and copy it; the application shall not send the response automatically. | Must Have | Implemented |
| FR-13 | An agent shall be able to select and save one of the supported statuses: Submitted, In Progress, or Resolved. | Must Have | Implemented |
| FR-14 | When the optional Gemini provider is unavailable, unconfigured, or produces rejected output, the application shall use the existing safe fallback where applicable. | Should Have | Implemented |

## 4. Non-functional requirements

| ID | Non-functional requirement | Priority | Status |
|---|---|---|---|
| NFR-01 | Ticket and assistant request inputs shall be validated, with clear client-facing errors for malformed requests, missing required values, and invalid status values. | Must Have | Implemented |
| NFR-02 | AI output shall be visibly identified as AI-generated or suggested and remain subject to employee or agent review. | Must Have | Implemented |
| NFR-03 | Employee messages, ticket content, and retrieved articles shall be treated as untrusted input; detected prompt injection or sensitive content shall not be passed to the LLM or used to produce an unsafe recommendation. | Must Have | Implemented safety checks and fallback/suppression |
| NFR-04 | Provider errors and credentials shall not be exposed in application responses or logs; provider calls shall have a bounded timeout. | Must Have | Implemented and covered by adapter tests |
| NFR-05 | AI suggestions shall not autonomously create or update tickets, change status or authoritative ticket fields, change access, or send messages. | Must Have | Implemented workflow boundary |
| NFR-06 | Automated tests shall be runnable without a live Gemini API key by using synthetic ticket data and mocked provider responses. | Should Have | Implemented test setup |

### Current non-functional limitations

The prototype has no production authentication or authorization. Its synthetic dataset does not establish real-world model performance. Live Gemini response-draft requests have intermittently timed out; local fallback behavior is available, and consistent provider availability is not guaranteed. No production service-level, availability, accessibility, or security certification is claimed here.

## 5. User stories and acceptance criteria

### US-E01 — Describe an issue and get clarification

**Role:** Employee
**Priority:** Must Have

**Story:** As an employee, I want to describe my IT issue and answer relevant follow-up questions so I can provide enough context for a support request.

**Acceptance criteria**

- **Given** I have opened a support conversation, **When** I describe an unclear issue, **Then** the assistant asks for relevant clarification and does not claim a diagnosis.
- **Given** I describe a recognizable IT issue, **When** the assistant processes it, **Then** it may identify a likely category and retrieve relevant existing knowledge-base content for my review.
- **Given** no relevant knowledge article is found, **When** I ask for unsupported guidance, **Then** the assistant says it cannot substantiate a solution rather than inventing instructions.

### US-E02 — Review and confirm an assistant ticket

**Role:** Employee
**Priority:** Must Have

**Story:** As an employee, I want to review and edit the ticket draft and explicitly confirm it so that no ticket is submitted without my approval.

**Acceptance criteria**

- **Given** the assistant has collected the required draft information, **When** it prepares a ticket draft, **Then** I can review and edit its subject, description, category, impact, and urgency.
- **Given** a draft is awaiting review, **When** I decline or have not confirmed, **Then** no ticket is created.
- **Given** a valid draft is awaiting review, **When** I explicitly confirm submission, **Then** the application creates and stores the ticket and displays its unique ticket ID.

### US-E03 — Submit through the direct ticket form

**Role:** Employee
**Priority:** Should Have

**Story:** As an employee, I want an alternative direct form so that I can submit a ticket without using the conversational assistant.

**Acceptance criteria**

- **Given** I open the direct form, **When** I provide valid required fields and submit, **Then** the application validates and stores the ticket and displays a success message with the ticket ID.
- **Given** I omit a required field or provide an invalid category, impact, or urgency, **When** I submit, **Then** the application rejects the request and identifies the validation error.

### US-A01 — View the ticket queue and AI suggestions

**Role:** Support Agent
**Priority:** Must Have

**Story:** As a support agent, I want to see submitted tickets and review AI category and knowledge-base suggestions so I can inspect the request with relevant context.

**Acceptance criteria**

- **Given** at least one ticket has been stored, **When** I open or refresh the agent dashboard, **Then** the ticket appears with its stored details and current status.
- **Given** the ticket queue is displayed, **When** AI suggestions are available, **Then** the category and knowledge-base suggestions are labeled as suggestions for agent review and do not alter the stored ticket fields.

### US-A02 — Review ticket summary and response draft

**Role:** Support Agent
**Priority:** Should Have

**Story:** As a support agent, I want a concise ticket summary and an editable response draft so I can review the issue and prepare a human response.

**Acceptance criteria**

- **Given** a ticket includes a description and any recorded employee conversation, **When** its summary is displayed, **Then** the summary uses supplied facts and identifies missing information without inventing causes or resolution.
- **Given** relevant knowledge-base guidance exists, **When** a response draft is prepared, **Then** troubleshooting guidance is limited to that source and the draft identifies its AI-generated status.
- **Given** evidence is insufficient or unsafe input is detected, **When** draft assistance is shown, **Then** the application asks for clarification or suppresses the draft rather than presenting unsupported instructions.

### US-A03 — Approve a draft for manual use

**Role:** Support Agent
**Priority:** Must Have

**Story:** As a support agent, I want to edit and explicitly approve an AI draft before copying it so that the application does not send an unreviewed message.

**Acceptance criteria**

- **Given** a response draft is displayed, **When** I edit it, **Then** it must be approved again before the copy action is enabled.
- **Given** I approve the current non-empty draft, **When** the UI reports approval, **Then** it says the response has not been sent.
- **Given** I copy an approved draft, **When** the copy action succeeds, **Then** the UI reports it was copied but not sent.

### US-A04 — Manually update ticket status

**Role:** Support Agent
**Priority:** Must Have

**Story:** As a support agent, I want to manually select and save the ticket status so the ticket reflects my workflow decision.

**Acceptance criteria**

- **Given** a ticket is in the queue, **When** I select Submitted, In Progress, or Resolved and save, **Then** the application persists the selected status and refreshes the queue.
- **Given** a status value is invalid or missing, **When** an update is submitted, **Then** the application rejects it and leaves the ticket status unchanged.
- **Given** AI assistance is generated or refreshed, **When** the result is returned, **Then** the ticket status remains unchanged unless I separately submit a manual status update.

## 6. Traceability: requirements, stories, and existing tests

Test references below are existing test functions. “Coverage” means a test with that name exists; it does not assert a test result in this document.

| Requirement(s) | User story | Existing test coverage |
|---|---|---|
| BR-01, FR-01, FR-02 | US-E01 | `test_follow_up_clarifies_an_unclear_issue`; `test_answer_quotes_only_existing_knowledge_base_content`; `test_unsupported_question_does_not_get_an_invented_answer` in `tests/test_assistant.py` |
| BR-02, FR-04, FR-05 | US-E02 | `test_draft_is_available_before_any_ticket_is_created`; `test_employee_can_edit_and_confirm_draft`; `test_confirmation_requires_a_pending_draft` in `tests/test_assistant.py`; `test_employee_assistant_uses_llm_and_requires_explicit_confirmation` in `tests/test_llm_features.py` |
| FR-06, FR-07 | US-E03 | `test_ticket_creation_returns_unique_id_and_persists_ticket`; `test_required_fields_are_validated`; `test_ticket_creation_rejects_non_json_malformed_and_missing_fields` in `tests/test_app.py` |
| BR-03, FR-08, FR-09 | US-A01 | `test_agent_queue_includes_ai_suggestions_without_changing_ticket` in `tests/test_app.py`; `test_classifier_predicts_a_supported_category` and `test_knowledge_retrieval_returns_relevant_existing_article` in `tests/test_ai.py` |
| BR-04, FR-10, FR-11 | US-A02 | `test_summary_uses_ticket_facts_and_lists_missing_details`; `test_response_draft_uses_existing_knowledge_base_guidance`; `test_unsupported_issue_gets_clarification_not_invented_steps` in `tests/test_agent_assistance.py`; `test_ticket_summary_and_agent_draft_use_llm_and_grounded_article_text` in `tests/test_llm_integration.py` |
| BR-05, FR-12 | US-A03 | `test_reading_drafts_does_not_send_or_update_ticket_fields` in `tests/test_agent_assistance.py`; `agent can edit, approve, and explicitly copy a draft without sending it` in `tests/agent_dashboard.test.js` |
| BR-03, BR-05, FR-13 | US-A04 | `test_support_agent_can_update_ticket_status`; `test_invalid_status_is_rejected_without_changing_ticket` in `tests/test_app.py`; `agent status control sends a manual update and reloads the queue` in `tests/agent_dashboard.test.js` |
| NFR-01 | US-E02, US-E03, US-A04 | `test_ticket_creation_rejects_non_json_malformed_and_missing_fields`; `test_invalid_status_is_rejected_without_changing_ticket` in `tests/test_app.py` |
| NFR-02, NFR-05 | US-E02, US-A01, US-A03, US-A04 | `test_employee_assistant_uses_llm_and_requires_explicit_confirmation`; `test_agent_summary_and_response_draft_use_llm_without_ticket_mutation` in `tests/test_llm_features.py`; `test_reading_drafts_does_not_send_or_update_ticket_fields` in `tests/test_agent_assistance.py`; dashboard draft and status tests in `tests/agent_dashboard.test.js` |
| NFR-03 | US-E01, US-A02 | `test_prompt_injection_is_refused_and_not_added_to_context` in `tests/test_assistant.py`; `test_employee_prompt_injection_is_not_sent_to_llm`; `test_sensitive_employee_content_is_not_sent_to_llm`; `test_injected_retrieved_article_is_not_sent_to_employee_llm`; `test_injected_retrieved_article_is_excluded_from_agent_draft` in `tests/test_llm_integration.py` |
| NFR-04, FR-14 | US-E01, US-A02 | `test_http_error_does_not_expose_provider_body_or_api_key`; `test_timeout_is_reported_as_a_safe_provider_error`; `test_generation_service_uses_fallback_on_provider_failure` in `tests/test_llm.py`; `test_provider_error_details_and_key_canary_are_not_logged`; `test_unavailable_provider_uses_fallback_without_changing_ticket` in `tests/test_llm_features.py` |
| NFR-06 | All stories | LLM feature tests inject mock clients; `test_queue_refresh_does_not_make_llm_calls` in `tests/test_llm_integration.py` |

## 7. Proposed features not included as implemented requirements

The following are not current system requirements because they are not implemented: production authentication or authorization, an employee ticket-history view, automated assignment or routing, automated priority changes, employee notifications, and automated response sending. Any future inclusion requires separate requirements and approval.
