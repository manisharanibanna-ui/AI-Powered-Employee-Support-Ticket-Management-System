# Project Charter: AI-Powered Employee Support Ticket Management System

**Document status:** Updated to describe the implemented capstone prototype and distinguish it from proposed future work
**Project status:** Working prototype; not approved or verified for production use

## 1. Project Background

Employees can experience IT support issues involving hardware, software, networks, or access. This capstone project provides a web-based way to submit and manage synthetic IT support tickets, with AI-assisted employee guidance and support-agent recommendations.

The project began as a proposed solution to be validated. The current repository contains a working prototype; it does not establish that an organization has adopted it or that organizational support processes, volumes, or outcomes have been measured.

## 2. Business Problem Statement

Employees need a clear way to describe IT issues and submit support requests. Support agents need to review incoming requests, update ticket status, and make use of relevant information when preparing a response.

The prototype demonstrates a potential workflow for these needs. The extent of any current organizational problem, and whether this prototype improves service, effort, or employee experience, remains unverified.

## 3. Target Users and Stakeholders

### Target users

- **Employees/requesters:** Describe an IT issue, answer assistant follow-up questions, review a ticket draft, and explicitly confirm ticket submission.
- **Support agents:** Review submitted tickets, AI-generated suggestions and response drafts, and manually update ticket status.

### Stakeholder groups

Potential stakeholder groups include IT support leadership and agents, employees, a project sponsor or owner, information security and privacy representatives, and owners of relevant IT platforms. Individual stakeholders, decision rights, and approvals have not been identified or confirmed for this capstone.

## 4. Current Business Challenges

The following remain potential discovery topics rather than verified organizational findings:

- Employees may have difficulty describing issues with enough detail for triage.
- Support staff may need to interpret, categorize, and respond to requests manually.
- Employees may need clearer visibility of request submission and progress.
- Useful support knowledge may not be easy to find at the point of need.

The prototype does not establish the frequency, impact, or current organizational state of these challenges.

## 5. Project Objectives

The original objectives remain to:

- Demonstrate a consistent workflow for submitting and managing IT support requests.
- Help employees provide useful issue details and review their request before submission.
- Give support agents a queue for reviewing requests and updating status.
- Evaluate AI assistance as decision support, with human review and clear safety boundaries.
- Keep claims about benefits and performance tied to measured, validated evidence.

These are project objectives; no business benefits or organizational improvements have been measured or established.

## 6. Implemented Prototype

The current application includes:

- An employee portal with a direct ticket form and a conversational support assistant.
- Follow-up questions to collect issue details, including affected-user scope and work impact.
- Retrieval of relevant content from the local knowledge base. Unsupported questions are not treated as verified guidance.
- A proposed ticket draft that the employee can review and edit. The assistant workflow creates a ticket only after explicit employee confirmation and displays the resulting ticket ID.
- A support-agent dashboard that lists submitted tickets and allows an agent to set status to **Submitted**, **In Progress**, or **Resolved**.
- A scikit-learn ticket-category suggestion and knowledge-base article suggestions for agent review.
- AI-generated ticket summaries and support-agent response drafts. Drafts are reviewable and editable; agents must approve a draft for manual use. The application does not send responses automatically.
- An optional Google Gemini API integration through an OpenAI-compatible chat-completions adapter. The application has a local fallback when the provider is unavailable, not configured, or its output is rejected. Mocked tests cover provider-dependent behavior; intermittent live Gemini response-draft timeouts have been observed.

AI output is advisory. It does not independently create, resolve, or update tickets; change authoritative ticket status or other ticket fields; grant or change access; or send agent responses. Ticket submission and status changes remain explicit workflow actions.

## 7. Technology Stack

The implemented prototype uses:

- **Python** and **Flask** for the application backend and HTTP routes.
- **SQLite** for persistent ticket storage.
- **HTML, CSS, and JavaScript** for the browser interfaces.
- **scikit-learn** for the baseline ticket-category classifier and knowledge-base similarity retrieval.
- **Google Gemini API** as an optional LLM provider through the existing OpenAI-compatible adapter, with local fallback behavior.
- **GitHub** for source hosting and **GitHub Actions** for automated Python and JavaScript tests.

The prototype's automated test suite uses synthetic data and mocked LLM responses and does not require a live Gemini API key.

## 8. Proposed and Future Features

The following items were proposed during initial planning but are not part of the confirmed implemented prototype:

- Employee authentication, authorization, identity, or personalized ticket history.
- Employee notifications about ticket receipt or status changes.
- Agent assignment, team routing, or automated prioritization.
- Attachments, asset context, or integration with identity, service-management, notification, or asset systems.
- Administrative configuration of categories, queues, and workflow rules.
- Operational dashboards and organizational KPI reporting.
- A production deployment, operational support model, or approved service-level commitments.

Any future work requires requirements review, feasibility and risk assessment, and appropriate stakeholder approval. No such approval is implied here.

## 9. Out-of-Scope and Safety Boundaries

- The prototype does not remediate employee devices, networks, or accounts.
- AI must not make access or security changes, autonomously resolve tickets, or send messages to employees.
- Production identity, authentication, authorization, privacy controls, and operational processes are not delivered.
- The project does not claim measured savings, improved service levels, or other business outcomes.

## 10. Assumptions, Constraints, and Limitations

- **Synthetic data:** The included ticket dataset is synthetic and is not evidence of real employee demand or production model performance.
- **No production authentication or authorization:** The agent dashboard and application are a local demonstration prototype and must not be exposed as a production service.
- **LLM availability:** Gemini is optional and requires local configuration. Provider responses may be unavailable, rejected by validation, or time out; the local fallback remains available.
- **Response-draft reliability:** Intermittent live Gemini timeouts have been observed for agent response drafts. This behavior is a known limitation; no claim of consistent live response-draft availability is made.
- **Human review:** AI categories, summaries, retrieved articles, and response drafts are suggestions. Employees confirm ticket creation; agents retain responsibility for reviewing drafts and manually managing ticket status.
- **Unverified organizational context:** Sponsors, stakeholder approvals, existing processes, baselines, targets, compliance obligations, and integration capabilities have not been confirmed.

## 11. Proposed Success Metrics and Value Measurement

The following are candidate measures for a future evaluation, not established results:

- Ticket information completeness at submission.
- Time to first meaningful support response and time to resolution.
- Correct initial support-team routing and subsequent reassignment rate, if routing is implemented.
- Employee and agent feedback on usability and usefulness.
- AI suggestion quality, including category evaluation and agent acceptance or correction rates.
- AI safety outcomes, including inappropriate recommendations, overrides, and privacy or security incidents.

Definitions, data sources, owners, reporting cadence, baselines, targets, and go/no-go thresholds require stakeholder agreement before any organizational value or success claim can be made. The current prototype does not provide verified organizational KPI results.
