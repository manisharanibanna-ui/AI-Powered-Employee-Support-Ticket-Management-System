# Activity 04: Employee AI Support Assistant

> **Historical implementation stage:** This document describes the original
> retrieval-based assistant before the optional LLM integration in Activity
> 06. It is not a description of the current overall LLM-enabled system.
> Current provider configuration, feature behavior, and fallback are documented
> in [Activity 06](./06_LLM_Integration.md) and
> [Activity 07](./07_LLM_Feature_Integration_Testing.md).

## Overview

At this implementation stage, Activity 04 added an employee-facing support
conversation to the Flask ticket application. The assistant used a
deterministic, retrieval-based implementation and did not use a generative
model or live LLM provider.

The assistant reuses the existing ticket-category classifier and local
knowledge-base retriever. It can ask for more detail when the classifier
abstains, show potentially relevant existing knowledge articles, collect
impact and urgency, and prepare an editable ticket draft. It does not create a
ticket until the employee explicitly confirms the reviewed draft.

## Implemented workflow

1. The employee starts a session in the portal and sees a notice that the
   assistant is retrieval-based and that no live LLM is connected.
2. The employee describes an IT issue. The assistant passes the issue text to
   the existing classifier and article retriever.
3. If the classifier requests clarification, the assistant asks which device,
   application, or service is affected and what happened. It does not present
   an uncertain category as confirmed.
4. Retrieved article content is shown as a potentially relevant source, not a
   confirmed diagnosis or guaranteed fix. If no article is retrieved, the
   assistant says it cannot support an answer from the knowledge base and
   recommends support review rather than guessing.
5. Once the issue is sufficiently clear, the assistant asks how many people
   are affected and whether work is blocked. These answers populate impact and
   urgency fields in a proposed draft; the employee can edit all draft fields.
6. No ticket is created during the conversation or draft review. The
   employee's explicit confirmation submits the validated draft through the
   normal Flask ticket-creation workflow and returns its unique ticket ID.

The assistant endpoints are `POST /api/assistant/start`,
`POST /api/assistant/message`, and `POST /api/assistant/confirm`. Ticket
creation and database writes remain in the application routes; the assistant
does not update ticket status, perform access actions, or look up other
employees' tickets.

## Safety and data handling

- Employee messages are treated as untrusted text. Basic prompt-injection
  patterns requesting internal prompts, secrets, configuration, or other
  users' tickets are refused and are not added to the conversation context.
- The assistant does not execute commands, collect passwords, change
  permissions, or independently create, resolve, or update tickets.
- Category suggestions and retrieved articles remain suggestions. No
  confidence score is presented as a probability, and no article is fabricated.
- Message length is limited to 2,000 characters, and accumulated issue text is
  limited to 4,000 characters.
- Conversation state is held in process memory, associated with an opaque ID
  in the signed browser session. It is not stored in SQLite and is lost on
  restart. The in-memory store is limited to 500 active conversations and may
  evict its least-recently-used conversation when full.
- Use synthetic content only. The prototype does not implement employee
  authentication or authorization and is intended only for local
  demonstration, not production or public-network deployment.

## Verification

The following checks were run for this implementation:

- `python -m unittest discover -s tests -v`: **22 tests passed**, including
  10 assistant tests for conversation start, clarification, knowledge-base
  grounding, unsupported questions, prompt-injection refusal, draft editing,
  confirmation gating, and per-session context isolation.
- `node --check` passed for `assistant.js`, `agent_dashboard.js`, and
  `employee.js`.
- A local Flask smoke test completed a conversation, retrieved article
  `KB-HW-002`, verified the ticket list was empty before confirmation, and
  confirmed creation of one persisted ticket with a unique ID and `Submitted`
  status.

These are functional checks of the prototype, not an independent human
assessment or a measure of production performance. The assistant does not
generate novel prose from a language model, so no generative-answer quality
score or LLM latency/cost evaluation is claimed. Existing classifier metrics
are documented separately in
[03_Baseline_Classifier_Evaluation.md](./03_Baseline_Classifier_Evaluation.md).

## Limitations and next steps

- The dialog, clarification rules, and prompt-injection checks are
  deterministic and intentionally simple; they may fail to recognize
  paraphrased or novel requests.
- Impact and urgency are parsed from a small set of phrases. Employees must
  review and correct the resulting draft.
- Knowledge retrieval may return irrelevant content or miss a useful article.
  Returned articles are suggestions, not verified solutions.
- In-memory conversation state is single-process and not durable or shared
  between server workers.
- There is no live LLM integration, authentication, authorization, privacy
  review, or production security assessment.
- Any future LLM integration should use a separate provider adapter with
  credentials supplied through environment variables, retain human review and
  explicit ticket confirmation, and be evaluated independently before use.
