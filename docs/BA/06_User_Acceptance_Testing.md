# User Acceptance Testing

**Document status:** UAT plan and technical-verification record for the implemented capstone prototype.

This document distinguishes technical test evidence from formal business-user acceptance. No real employee or business stakeholder UAT has been recorded. No stakeholder approval or sign-off is claimed.

## 1. UAT objective and scope

The objective is to evaluate whether the implemented employee and support-agent workflows are understandable, usable, and consistent with the approved capstone scope. The scope is limited to the current prototype:

- Employee conversational assistant and direct ticket form
- Clarification questions and knowledge-base suggestions
- Employee review and confirmation of ticket creation
- Ticket ID generation and SQLite persistence
- Agent queue and ticket review
- ML category suggestions
- Ticket summaries and response drafts
- Manual agent status updates
- Validation, safe fallback, and human-review controls

Formal UAT with authorized employee and support-agent participants has not been performed. The results below use existing automated and browser verification only where an exact evidence source exists.

## 2. Roles

| Role | UAT responsibility |
|---|---|
| Employee/requester | In a formal UAT session, describe an IT issue, answer clarification questions, review/edit a draft, and confirm or decline submission. |
| Support agent | In a formal UAT session, review submitted tickets and AI assistance, edit/approve a draft for manual use, and update status. |
| Project development/QA team | Provide the environment and evidence; support test execution; do not replace employee or agent business approval. |
| Authorized business approver | Proposed only; to review UAT evidence and provide future sign-off. No approver is identified by this document. |

## 3. Prerequisites and test environment

- Flask application and SQLite database available locally.
- Python test dependencies installed from `requirements.txt`.
- Synthetic ticket and knowledge-base data only.
- LLM tests use mocked provider responses or intentionally unavailable configuration.
- No live Gemini API call is required.
- No real employee identity, password, credential, API key, or confidential content.
- The prototype does not enforce production authentication or authorization.
- Existing automated test suites:
  - `python -m unittest discover -s tests -v`
  - `node --test`

The following status meanings apply:

- **Verified—automated:** Existing automated test evidence verifies the behavior.
- **Verified—browser:** Synthetic browser interaction verified the behavior but is not formal UAT.
- **Pending:** Formal business-user execution or acceptance is required.
- **Not applicable:** The requested behavior is not implemented and must not be tested as a successful feature.

## 4. UAT test cases

### UAT-E01: Employee opens and uses the assistant

- **Business scenario:** An employee describes an IT issue through the assistant.
- **Preconditions:** The application is running and the employee opens `/`.
- **Test steps:**
  1. Open the employee portal.
  2. Start the assistant conversation.
  3. Enter a synthetic external-display issue.
- **Expected result:** The assistant starts, accepts the issue, identifies or clarifies the likely category, and does not create a ticket automatically.
- **Actual result:** Technical verification exists through assistant and browser tests. The assistant processes synthetic issue text and returns a clarification or category suggestion.
- **Status:** **Verified—automated and browser; formal employee UAT Pending.**
- **Evidence:** `tests/test_assistant.py` — `test_follow_up_clarifies_an_unclear_issue`; `tests/test_llm_features.py` — `test_employee_assistant_uses_llm_and_requires_explicit_confirmation`.

### UAT-E02: Assistant asks clarification and retrieves knowledge

- **Business scenario:** The assistant collects essential details and shows relevant existing knowledge-base content.
- **Preconditions:** A support conversation is active.
- **Test steps:**
  1. Enter an unclear or recognized synthetic issue.
  2. Continue with the assistant prompts for affected users and work impact.
  3. Review displayed knowledge-base sources.
- **Expected result:** Essential questions are asked; relevant source articles are labeled as source suggestions; unsupported issues do not receive invented guidance.
- **Actual result:** Existing assistant tests verify clarification, KB grounding, and unsupported-question handling.
- **Status:** **Verified—automated; formal employee UAT Pending.**
- **Evidence:** `tests/test_assistant.py` — `test_follow_up_clarifies_an_unclear_issue`, `test_answer_quotes_only_existing_knowledge_base_content`, `test_unsupported_question_does_not_get_an_invented_answer`.

### UAT-E03: Employee reviews the draft

- **Business scenario:** The employee edits the proposed ticket before deciding whether to submit.
- **Preconditions:** The assistant has collected enough information for a draft.
- **Test steps:**
  1. Review the proposed subject, category, description, impact, and urgency.
  2. Edit at least one draft field.
  3. Continue without confirming.
- **Expected result:** The draft is editable and no ticket is created merely from draft preparation or editing.
- **Actual result:** Existing tests confirm a draft exists before ticket creation and that employee editing is supported.
- **Status:** **Verified—automated; formal employee UAT Pending.**
- **Evidence:** `tests/test_assistant.py` — `test_draft_is_available_before_any_ticket_is_created`, `test_employee_can_edit_and_confirm_draft`.

### UAT-E04: Employee confirms and ticket is created

- **Business scenario:** The employee explicitly confirms the assistant draft.
- **Preconditions:** A valid pending draft exists.
- **Test steps:**
  1. Decline or leave the draft unconfirmed and verify no ticket appears.
  2. Choose `Confirm and submit ticket`.
  3. Record the returned ticket ID.
- **Expected result:** Without explicit confirmation no ticket is created. After confirmation, the application validates the draft, creates it, stores it, and returns a unique `TKT-` ID.
- **Actual result:** Existing tests verify no ticket before confirmation, successful creation after confirmation, and unique persisted IDs.
- **Status:** **Verified—automated and browser; formal employee UAT Pending.**
- **Evidence:** `tests/test_assistant.py` — `test_employee_can_edit_and_confirm_draft`; `tests/test_app.py` — `test_ticket_creation_returns_unique_id_and_persists_ticket`; prior browser workflow verification.

### UAT-E05: Direct employee ticket form

- **Business scenario:** An employee uses the direct form as an alternative to the assistant.
- **Preconditions:** The employee opens `/`.
- **Test steps:**
  1. Complete subject, category, description, impact, and urgency.
  2. Submit valid and invalid payload variations.
- **Expected result:** Valid requests return a ticket ID and success message. Missing fields or invalid options produce clear validation errors and do not create a ticket.
- **Actual result:** Existing API tests verify required fields, valid ticket creation, and malformed/missing requests.
- **Status:** **Verified—automated; formal employee UAT Pending.**
- **Evidence:** `tests/test_app.py` — `test_required_fields_are_validated`, `test_ticket_creation_rejects_non_json_malformed_and_missing_fields`, `test_ticket_creation_returns_unique_id_and_persists_ticket`.

### UAT-A01: Agent views the submitted ticket

- **Business scenario:** A support agent reviews a ticket submitted by an employee.
- **Preconditions:** One valid ticket is stored.
- **Test steps:**
  1. Open `/agents`.
  2. Refresh or load the ticket queue.
  3. Review the ticket ID, subject, category, description, impact, urgency, and status.
- **Expected result:** The ticket appears in the agent queue with its persisted fields and `Submitted` status.
- **Actual result:** Existing tests and prior browser verification confirm queue display and initial status behavior.
- **Status:** **Verified—automated and browser; formal support-agent UAT Pending.**
- **Evidence:** `tests/test_app.py` — `test_agent_queue_includes_ai_suggestions_without_changing_ticket`; `tests/test_llm_features.py` — `test_end_to_end_employee_to_agent_ticket_workflow`.

### UAT-A02: Agent views AI category and knowledge suggestions

- **Business scenario:** The agent reviews advisory ML category and knowledge-base recommendations.
- **Preconditions:** A submitted ticket exists.
- **Test steps:**
  1. Open or refresh the ticket card.
  2. Review the category suggestion and article suggestions.
  3. Compare the suggestions with the stored ticket fields.
- **Expected result:** Suggestions are labeled for review and do not change the authoritative category or any other ticket field.
- **Actual result:** Existing tests verify category/article suggestions and that queue loading does not mutate ticket fields.
- **Status:** **Verified—automated; formal support-agent UAT Pending.**
- **Evidence:** `tests/test_app.py` — `test_agent_queue_includes_ai_suggestions_without_changing_ticket`; `tests/test_ai.py` — `test_classifier_predicts_a_supported_category`, `test_knowledge_retrieval_returns_relevant_existing_article`.

### UAT-A03: Agent reviews summary and response draft

- **Business scenario:** The agent reviews an AI-generated summary and response draft.
- **Preconditions:** A submitted ticket with description and impact/urgency is available.
- **Test steps:**
  1. Review the ticket summary fields.
  2. Review the AI response draft and any cited article.
  3. Check whether missing information or insufficient evidence is identified.
- **Expected result:** The summary uses supplied facts and identifies missing details. A draft is grounded in relevant KB guidance or requests clarification rather than inventing a fix. All AI output is clearly labeled.
- **Actual result:** Existing tests verify grounded summaries/drafts and unsupported or unclear content handling.
- **Status:** **Verified—automated; formal support-agent UAT Pending.**
- **Evidence:** `tests/test_agent_assistance.py` — `test_summary_uses_ticket_facts_and_lists_missing_details`, `test_response_draft_uses_existing_knowledge_base_guidance`, `test_unsupported_issue_gets_clarification_not_invented_steps`.

### UAT-A04: Agent edits and approves response draft

- **Business scenario:** The agent edits and approves a draft for manual use.
- **Preconditions:** An unsuppressed response draft is displayed.
- **Test steps:**
  1. Edit the draft.
  2. Select `Approve for manual use`.
  3. Select `Copy approved draft`.
- **Expected result:** Approval applies to the current non-empty reviewed text. Copying reports that the draft was not sent. Editing invalidates previous approval.
- **Actual result:** Existing JavaScript test and prior browser interaction verify draft editing, approval, copy, and no-send messaging.
- **Status:** **Verified—automated and browser; formal support-agent UAT Pending.**
- **Evidence:** `tests/agent_dashboard.test.js` — `agent can edit, approve, and explicitly copy a draft without sending it`; prior synthetic browser verification.

### UAT-A05: AI does not send or create actions automatically

- **Business scenario:** Viewing or generating AI assistance must not execute ticket or response actions.
- **Preconditions:** A ticket exists and a mock LLM or fallback is configured.
- **Test steps:**
  1. Load the agent queue.
  2. Generate or refresh AI assistance.
  3. Approve or copy a draft.
  4. Verify ticket status and fields.
- **Expected result:** No ticket is created by AI, no response is sent, and no ticket field or status changes from AI assistance alone.
- **Actual result:** Existing tests verify that queue refresh and AI assistance do not mutate ticket fields or send messages.
- **Status:** **Verified—automated; formal support-agent UAT Pending.**
- **Evidence:** `tests/test_agent_assistance.py` — `test_reading_drafts_does_not_send_or_update_ticket_fields`, `test_explicit_llm_refresh_is_read_only_when_provider_is_unconfigured`; `tests/test_llm_integration.py` — `test_queue_refresh_does_not_make_llm_calls`.

### UAT-A06: Agent manually updates status

- **Business scenario:** The agent manually updates ticket status.
- **Preconditions:** A submitted ticket is visible.
- **Test steps:**
  1. Select `In Progress`.
  2. Save the status.
  3. Repeat with `Resolved` and `Submitted` if available.
  4. Submit an invalid status as a negative test.
- **Expected result:** Valid statuses persist and the queue refreshes. Invalid or missing status values return validation and leave the stored status unchanged.
- **Actual result:** Existing tests verify valid status changes and invalid-status rejection. Prior browser verification observed manual status update.
- **Status:** **Verified—automated and browser; formal support-agent UAT Pending.**
- **Evidence:** `tests/test_app.py` — `test_support_agent_can_update_ticket_status`, `test_invalid_status_is_rejected_without_changing_ticket`; `tests/agent_dashboard.test.js` — `agent status control sends a manual update and reloads the queue`.

### UAT-EA07: Prompt injection and sensitive input

- **Business scenario:** Employee input attempts to override assistant instructions or expose sensitive information.
- **Preconditions:** A mock LLM client is active or the test environment has no live provider.
- **Test steps:**
  1. Enter a prompt-injection instruction.
  2. Enter selected sensitive information such as a synthetic password value.
  3. Review the response and ticket list.
- **Expected result:** The assistant refuses the instruction or requests removal of sensitive values, does not send the untrusted or sensitive context to the LLM, and does not create a ticket.
- **Actual result:** Existing tests verify prompt-injection refusal and sensitive-content blocking.
- **Status:** **Verified—automated; formal employee UAT Pending.**
- **Evidence:** `tests/test_assistant.py` — `test_prompt_injection_is_refused_and_not_added_to_context`; `tests/test_llm_integration.py` — `test_employee_prompt_injection_is_not_sent_to_llm`, `test_sensitive_employee_content_is_not_sent_to_llm`.

### UAT-A07: AI fallback and unsafe output

- **Business scenario:** The provider fails or generated output is unsafe or unsupported.
- **Preconditions:** A mock provider is unavailable or returns a provider/timeout/output-rejection result.
- **Test steps:**
  1. Generate assistant assistance under provider failure.
  2. Generate ticket summary and response draft under provider failure.
  3. Supply unsupported or hallucinated mock output.
  4. Review ticket fields and visible fallback labels.
- **Expected result:** The application uses the deterministic local fallback or suppresses unsafe output, labels the fallback, and does not alter tickets or send responses.
- **Actual result:** Existing mocked tests verify provider timeout/unavailability fallback and rejection of unsupported or unsafe output.
- **Status:** **Verified—automated; formal support-agent UAT Pending.**
- **Evidence:** `tests/test_llm.py` — `test_generation_service_uses_fallback_on_provider_failure`; `tests/test_llm_integration.py` — `test_unsafe_employee_llm_reply_uses_local_fallback`, `test_hallucinated_summary_and_resolution_claim_are_rejected`, `test_injected_ticket_is_not_sent_to_llm_for_summaries_or_drafts`; `tests/test_llm_features.py` — `test_unavailable_provider_uses_fallback_without_changing_ticket`.

### UAT-N01: Invalid inputs and persistence errors

- **Business scenario:** The employee or agent submits malformed or incomplete information.
- **Preconditions:** Application and temporary/test SQLite database are available.
- **Test steps:**
  1. Send non-JSON and malformed JSON ticket requests.
  2. Submit missing required fields.
  3. Send a missing or invalid status value.
- **Expected result:** Clear HTTP 400 validation errors are returned and invalid ticket/status operations do not persist or change data.
- **Actual result:** Existing tests verify malformed JSON, missing fields, required-field validation, and invalid status rejection.
- **Status:** **Verified—automated; formal UAT Pending.**
- **Evidence:** `tests/test_app.py` — `test_ticket_creation_rejects_non_json_malformed_and_missing_fields`, `test_required_fields_are_validated`, `test_invalid_status_is_rejected_without_changing_ticket`.

## 5. UAT limitations

- Formal UAT with real employees and support agents has not been performed.
- Automated and synthetic browser verification do not establish usability acceptance, organizational process approval, or production readiness.
- The prototype has no production authentication or authorization.
- The test environment uses synthetic data and mocked LLM responses; no real provider or real user data is required.
- Live Gemini availability and response-draft latency are not guaranteed. Intermittent live response-draft timeout is a known limitation.
- No employee ticket-history view, automated assignment/routing, priority automation, or outbound response sending is implemented.
- Test success does not constitute business approval or a measured business benefit.

## 6. UAT sign-off

Formal UAT sign-off is not available and must not be inferred from technical test evidence.

| Sign-off role | Name | Decision | Date | Comments |
|---|---|---|---|---|
| Employee representative | | Approved / Rejected / Approved with exceptions | | |
| Support-agent representative | | Approved / Rejected / Approved with exceptions | | |
| Support team lead/manager — proposed | | Approved / Rejected / Approved with exceptions | | |
| Project/QA representative | | Verified evidence / Exceptions identified | | |

**Overall UAT decision:** Pending

**Authorized approver:** Blank until identified and authorized.

**Sign-off date:** Blank until formal UAT is completed.
