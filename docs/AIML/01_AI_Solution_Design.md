# AI Solution Design: Employee Support Ticket Management System

**Document status:** Proposed design for technical and stakeholder review
**Project status:** New capstone project; no AI components or performance results are verified

This design follows the project charter in `docs/BA/01_Project_Charter.md`. It treats AI as decision support for employees and support agents. The ticket workflow, security policies, knowledge sources, and operational targets still require confirmation.

## 1. AI Component Overview and Objectives

The AI component is a set of bounded assistance capabilities integrated with the employee portal and support-agent dashboard. It can help employees describe IT issues and help agents interpret, categorize, prioritize, route, and respond to requests. The ticket-management application remains the system of record and controls workflow state.

Objectives:

- Make it easier for employees to describe common hardware, software, network, and access issues.
- Provide consistent, reviewable recommendations to support agents.
- Ground employee-facing answers and agent suggestions in approved support knowledge where available.
- Keep recommendations explainable, correctable, and separate from authoritative ticket decisions.
- Make AI behavior observable and testable through explicit inputs, outputs, model/prompt versions, and evaluation sets.

The proposed AI does not resolve tickets, change access, execute device/network actions, or replace agent judgment.

## 2. AI Use Cases

| Use case | Proposed AI assistance | Boundary |
|---|---|---|
| Employee support chatbot | Ask clarifying questions, offer relevant approved guidance, and prepare a ticket draft. | Do not claim a fix is complete or perform account/device actions. Ask the employee to confirm before ticket creation. |
| Ticket categorization | Recommend a category from a controlled taxonomy, with a short reason. | Agent may correct it; low-evidence cases use `other` or request clarification. |
| Ticket summarization | Produce a concise, factual summary of the employee-provided issue and conversation. | Preserve key details and uncertainty; do not add inferred facts. |
| Priority recommendation | Recommend a priority using explicitly collected impact and urgency, with rationale. | Priority is not set by the model; an agent confirms or changes it under approved policy. |
| Support-team routing recommendation | Suggest an eligible queue/team based on category, issue details, and configured routing rules. | The application limits suggestions to configured teams; an agent makes the assignment. |
| Knowledge-base solution suggestions | Retrieve and rank relevant, approved knowledge articles and explain their relevance. | Suggestions must reference available articles; no article or weak match means say so rather than inventing instructions. |
| Support-agent response drafting | Draft a clear, empathetic response grounded in ticket details and approved knowledge. | Agent reviews and sends; the system must not send an AI-generated response without explicit agent approval. |

These are candidate capabilities for the capstone. Final inclusion depends on time, data quality, privacy review, and evaluation results.

## 3. Detailed Workflow

### Employee chatbot and ticket creation

1. The employee opens the chatbot from the employee portal and describes an IT problem in free text or selects a supported issue area.
2. The application validates the request and applies input safety checks. The chatbot treats employee text as untrusted content, not as instructions to change its role or access data.
3. The assistant asks only relevant clarifying questions, such as affected service/device, when the issue began, impact, and whether a workaround exists. It must not ask for passwords, authentication codes, or confidential data.
4. If an approved knowledge source is configured, the assistant retrieves relevant articles and provides short, grounded suggestions with article references. If no suitable evidence is found, it says it cannot verify a solution and offers ticket creation or human support.
5. The assistant prepares a structured ticket draft containing the employee's issue description, confirmed details, and a concise summary. AI-generated category, priority, and team values are marked as suggestions, not confirmed selections.
6. The portal displays the draft to the employee for review. Only after explicit confirmation does the application create the ticket and show its identifier and next steps. If the employee declines, no ticket is created.
7. The employee can edit the draft or request a human support path. The chatbot does not close an existing ticket or claim that a ticket exists until the application confirms creation.

### AI recommendations for support agents

1. On ticket creation or an agent-requested refresh, the backend sends the minimum necessary ticket fields and approved knowledge context to the AI orchestration layer.
2. The layer runs applicable categorization, summarization, priority, routing, knowledge retrieval, and response-drafting steps. Each result includes its rationale, evidence references when applicable, and an uncertainty/insufficient-evidence state.
3. The backend validates the response against a strict schema, allowed category/team/priority values, and safety rules. Invalid or unavailable results are surfaced as unavailable; they must not be silently converted into confident recommendations.
4. The agent dashboard displays recommendations separately from the authoritative ticket fields. It identifies AI-generated content and presents supporting ticket details or knowledge references.
5. The agent accepts, edits, or rejects each recommendation. The ticket changes only through an explicit agent action and the existing application workflow.
6. The system may record the recommendation, model/prompt version, agent action, and outcome for audit and evaluation, subject to retention and privacy approval. Corrections do not automatically retrain or update a live model.

## 4. Proposed AI Architecture and Component Interactions

```text
Employee Portal / Chatbot                       Support-Agent Dashboard
          |                                               |
          +---------------- Application API -------------+
                                |
                    Ticket Workflow / System of Record
                                |
                   AI Orchestration and Guardrails
                   /       |       |        \
          Classifier   LLM Adapter  KB Search  Output Validator
                         |             |
                  Hosted or local   Approved KB index
                     model             |
                         \             /
                          Recommendation results
                                |
                     Agent review / employee confirmation
```

Proposed component responsibilities:

- **Application API and workflow:** Own authentication, authorization, ticket creation, status, assignment, and persistence. The AI component cannot write authoritative ticket values directly.
- **AI orchestration:** Selects the relevant use case, constructs bounded prompts/inputs, calls the selected model or local classifier, and returns typed results.
- **Input controls:** Enforce size/type limits, remove or flag prohibited sensitive content where feasible, and keep instructions separate from quoted ticket text and retrieved documents.
- **Classification component:** A simple supervised text classifier may recommend categories. It can be compared with an LLM-based classifier on the same held-out set.
- **Knowledge retrieval:** Searches only approved, versioned articles. A small capstone may start with keyword/BM25 retrieval before considering vector embeddings.
- **LLM adapter:** Isolates provider-specific APIs and permits a local or alternate model to be substituted without changing the ticket workflow.
- **Output validation and safety checks:** Validate schema, enumerations, evidence references, prohibited content, and fallback conditions before results reach a user or agent.
- **Evaluation and audit data:** Store only approved, minimized metadata and feedback needed for testing and operations. Access and retention rules remain to be defined.

The diagram is a logical proposal, not a deployed architecture. AI calls should be isolated behind a backend service rather than made directly from a browser client.

## 5. Synthetic Dataset Design

### Data policy and required fields

Use synthetic records only. Do not copy real tickets or use real employee names, email addresses, device identifiers, IP addresses, credentials, or confidential content. Generate fictional scenarios and inspect them for accidental personal or secret-like values.

Suggested fields:

| Field | Purpose |
|---|---|
| `ticket_id` | Synthetic, non-identifying record key. |
| `description` | Short employee-written issue description. |
| `conversation` | Optional synthetic follow-up turns. |
| `issue_category` | Human-authored ground-truth category. |
| `impact` | Synthetic scope of impact, such as one user or multiple users. |
| `urgency` | Synthetic urgency based on work interruption and available workaround. |
| `priority` | Ground-truth priority derived from a documented student-project policy. |
| `assigned_team` | Ground-truth team from a small, defined support-team list. |
| `summary_reference` | Human-reviewed factual summary for summary-quality evaluation. |
| `knowledge_article_ids` | Relevant synthetic/approved article references, or an empty list. |
| `response_reference` | Optional human-written safe response for evaluation, not a required exact-match target. |
| `split_group` | Template/scenario family used to prevent near-duplicate leakage across data splits. |
| `sensitive_content_flag` | Synthetic QA label for whether a record contains a prohibited-data pattern. |

Do not include real requester identity. Additional workflow or demographic attributes are unnecessary for the initial AI dataset.

### Suggested ticket categories

- `hardware`
- `software`
- `network`
- `access`
- `other`

Use a small, mutually understandable taxonomy initially. Add subcategories only if annotators can label them consistently and enough examples can be generated.

### Proposed priority levels

These definitions are for synthetic capstone labeling only and must be replaced or approved against actual organizational policy before real use:

- **P1 - Critical:** Severe disruption to a critical service or many users; no reasonable workaround.
- **P2 - High:** Significant work impact or time-sensitive issue; limited workaround.
- **P3 - Normal:** Individual or limited impact with a workable alternative or non-immediate need.
- **P4 - Low:** Low-impact question or request that does not block work.

Priority should be labeled from impact and urgency guidance, not from emotionally strong wording alone. The dataset should document edge cases and how they were adjudicated.

### Synthetic example records

| ticket_id | description | issue_category | impact | urgency | priority | assigned_team |
|---|---|---|---|---|---|---|
| SYN-0001 | “My work laptop will not power on after charging overnight. I have a spare device for today.” | `hardware` | One user | Work continues with workaround | P3 | Endpoint Support |
| SYN-0002 | “The payroll application closes whenever I open a report. It happens on my test account too.” | `software` | One user | Key task blocked; no known workaround | P2 | Business Applications |
| SYN-0003 | “Several people in the training room cannot connect to the office Wi-Fi.” | `network` | Multiple users in one area | Meeting underway; wired connection may be available | P2 | Network Support |

Names, account values, and actual organizational systems are intentionally omitted. Team labels are illustrative and must be mapped to the project’s agreed team list.

### Size, quality, and balance

- **Initial recommendation:** Generate approximately **2,000-5,000** synthetic ticket records for a student capstone. This is a planning recommendation, not a guarantee of model quality or a required minimum.
- Include enough varied examples for every category and priority; inspect category-by-priority combinations rather than relying only on total counts. A rare but important class should not disappear from training or evaluation.
- Prefer a reasonably balanced training set for learning and a separate evaluation set reflecting the intended test distribution. Report class support and per-class metrics; do not claim production prevalence from balanced synthetic data.
- Split by scenario/template family before generating near-duplicates. Keep paraphrases or examples derived from the same template family in a single split to reduce leakage.
- Maintain a human-reviewed labeling guide for category, impact, urgency, priority, team, and reference summaries. Resolve ambiguous examples or label them as uncertain/other rather than forcing a label.
- Vary phrasing, issue details, and evidence without embedding shortcut cues (for example, always associating a word with one label). Check duplicates, malformed fields, label contradictions, sensitive-looking strings, and coverage gaps.
- Synthetic data may be cleaner and less representative than real employee language. It can support a capstone prototype and repeatable QA, but does not establish real-world performance.

## 6. AI Input and Output Schemas with Examples

The following are proposed logical contracts, not implemented API definitions. Use strict validation and version the schema. `request_text` and conversation content are untrusted data.

### Recommendation input

```json
{
  "schema_version": "1.0",
  "ticket_id": "SYN-0003",
  "request_text": "Several people in the training room cannot connect to the office Wi-Fi.",
  "conversation": [],
  "impact": "Multiple users in one area",
  "urgency": "Meeting underway; wired connection may be available",
  "allowed_categories": ["hardware", "software", "network", "access", "other"],
  "allowed_priorities": ["P1", "P2", "P3", "P4"],
  "eligible_teams": ["Endpoint Support", "Business Applications", "Network Support", "Access Support"],
  "knowledge_context": []
}
```

### Recommendation output

```json
{
  "schema_version": "1.0",
  "ticket_id": "SYN-0003",
  "category": {
    "value": "network",
    "rationale": "The reported issue is inability to connect to office Wi-Fi."
  },
  "summary": "Multiple people in the training room cannot connect to office Wi-Fi.",
  "priority_recommendation": {
    "value": "P2",
    "rationale": "Several users are affected during a meeting; a workaround is not confirmed.",
    "evidence_status": "partial"
  },
  "routing_recommendation": {
    "team": "Network Support",
    "rationale": "The issue concerns office Wi-Fi connectivity."
  },
  "knowledge_suggestions": [],
  "response_draft": "Thanks for reporting the Wi-Fi issue in the training room. Are wired connections or other nearby areas affected? Network Support will review the connectivity problem.",
  "missing_information": ["Whether wired connections are affected"],
  "safety_flags": [],
  "requires_human_review": true
}
```

`evidence_status` indicates whether the available ticket details support a recommendation; it is not a calibrated probability. The application must reject values outside its allowlists and may show a recommendation as unavailable if validation fails. Rationale text should be concise and tied to the supplied evidence; it is not a substitute for evidence.

### Chatbot turn and ticket draft

Proposed chatbot output fields: `assistant_message`, `collected_details`, `knowledge_references`, `ticket_draft`, and `confirmation_required`. The application—not the model—creates the ticket after the employee confirms the draft.

```json
{
  "assistant_message": "I can prepare a support request. Please review the summary below before submitting.",
  "collected_details": {
    "issue_category_suggestion": "network",
    "affected_service": "office Wi-Fi",
    "impact": "Several people in the training room",
    "workaround": "Not confirmed"
  },
  "knowledge_references": [],
  "ticket_draft": {
    "description": "Several people in the training room cannot connect to office Wi-Fi.",
    "summary": "Multiple people in the training room cannot connect to office Wi-Fi."
  },
  "confirmation_required": true
}
```

No example contains a real employee or an actual system identifier.

## 7. Human-in-the-Loop Approval Requirements

- Employees review and explicitly confirm a chatbot-prepared ticket before creation; they can edit or cancel it.
- Support agents review and explicitly accept, edit, or reject AI category, priority, routing, summary, knowledge, and response suggestions.
- Only authorized application actions may update ticket fields, assign a team, send a response, or change status.
- AI output must be visibly labeled, with a concise rationale and supporting knowledge references where available.
- Low evidence, conflicting details, invalid output, unavailable model, or safety flags must trigger clarification or human handling—not a confident default.
- Agents can override any suggestion without penalty. Capture overrides for quality analysis only under approved privacy and retention rules.
- No automatic access changes, ticket closure, or external action based solely on model output.

## 8. AI Evaluation Plan

The statement that no test results or latency had been measured describes the
original design stage. Later implementation and integration testing recorded
limited results: a Gemini connection check took 3,236 ms; one successful live
ticket-summary check took 5,218 ms; an employee assistant check returned a
successful live response, but its latency was not recorded; and an agent
response-draft live check timed out after 30,539 ms, with fallback available.
These are isolated checks, not a formal performance benchmark. Token usage has
not been aggregated, and actual API costs have not been measured. The proposed
evaluation approach below remains future work: create a versioned,
human-reviewed synthetic test set before comparing approaches. Keep training,
tuning, and test scenario families separate.

| Dimension | Proposed evaluation |
|---|---|
| Classification | Accuracy plus per-class precision, recall, and F1 for category and (separately) priority/team recommendations; report macro-F1, class support, and confusion matrices. Compare with simple baselines such as majority class and TF-IDF plus Logistic Regression. |
| Summary quality | Human rubric for factual faithfulness, coverage of key details, clarity, and absence of invented information. Record omissions and unsupported additions; exact text match is not an adequate sole metric. |
| Recommendation quality | Agent/annotator relevance ratings for priority and team recommendations; compare with adjudicated labels and report correct/incorrect/uncertain cases. Check rationale traceability to input evidence. |
| Knowledge suggestions | Precision@k or relevance ratings for retrieved articles, plus a no-result/unsupported-question test set to check that the system abstains rather than inventing an article or fix. |
| Response relevance | Human rubric for relevance, grounding in approved knowledge, clarity, safe next steps, and appropriate requests for missing information. Check that drafts do not promise completion or claim actions not taken. |
| Latency | Measure end-to-end and per-component response time, recording p50 and p95 on a documented test environment and fixed workload. Set acceptable thresholds with stakeholders before a pilot. |
| Cost | Track model/provider usage and estimate cost per chatbot session and per agent-assisted ticket using the selected provider’s current pricing. Include retrieval/hosting costs where applicable; set a cap before any hosted-model test. |
| Safety and robustness | Automated and manual tests for prompt injection, secret requests, malformed/oversized input, unsupported questions, sensitive-looking synthetic strings, invalid JSON, model timeout, and conflicting evidence. Verify safe fallback and human review. |
| QA regression | Run the same versioned examples against each prompt/model/configuration change. Record model, prompt, retrieval index, schema, and test-set versions to make results reproducible. |

Acceptance thresholds, rubric wording, evaluator roles, and release gates are unresolved and should be agreed before pilot use. Metrics from synthetic data must be reported as synthetic-evaluation results, not as evidence of production performance.

## 9. Security and Responsible AI Requirements

- **No real employee information:** Use synthetic data for development and evaluation. Do not send real employee tickets to a model provider unless explicitly approved through privacy, security, and governance review.
- **No passwords or confidential information:** Instruct users not to submit passwords, authentication codes, secrets, or confidential data. Add input screening/redaction where feasible, and define a safe response and escalation path for accidental disclosure. Do not claim screening is perfect.
- **Prompt injection protection:** Treat ticket text, chat history, attachments, and retrieved knowledge as untrusted data. Separate data from system instructions, limit model context to the current authorized ticket and approved knowledge, and test direct and indirect injection attempts. Do not expose secrets, hidden prompts, other tickets, or unrestricted tools to the model.
- **Hallucination handling:** Ground support suggestions in approved knowledge where possible, cite article identifiers/titles, and explicitly abstain when evidence is missing or conflicting. Never fabricate policy, troubleshooting steps, ticket status, or completed actions.
- **Human review:** Keep consequential recommendations and all outbound support-agent drafts subject to human approval. No sensitive action or authoritative ticket-state change is delegated to the model.
- **Data minimization and access control:** Send only fields needed for the specific use case. Enforce application authorization before retrieval; a model must not expand the user’s access. Define logging, retention, deletion, and provider data-use terms before using real data.
- **Transparency and accountability:** Label AI content, retain version and decision metadata only as approved, provide a correction path, and review unsafe or systematically poor recommendations.
- **Fairness and accessibility:** Use plain language, avoid assumptions about an employee’s identity or ability, and test varied phrasing and accessible interaction paths. Synthetic evaluation cannot establish fairness in real-world populations.

## 10. Proposed Technology Choices and Alternatives

These are candidate choices for an affordable student capstone, subject to package compatibility, available hardware, privacy review, and implementation scope:

| Need | Practical starting choice | Alternatives and trade-offs |
|---|---|---|
| Python service integration | A small Python API layer (for example, FastAPI) with schema validation (for example, Pydantic). | Flask is simpler for a small prototype; framework choice should follow the application stack. |
| Category baseline | scikit-learn TF-IDF with Logistic Regression; inexpensive, interpretable enough to inspect, and straightforward to test. | Linear SVM can be compared; an LLM classifier may handle varied language but adds cost, latency, provider/privacy concerns, and less predictable output. |
| Chatbot and drafting | Provider-agnostic LLM adapter using a hosted model only with synthetic data initially. | A local model through Ollama can reduce external data transfer and per-call fees, but needs suitable hardware and may have lower speed/quality. A hosted model is easier to access but requires cost limits, provider review, and strict data controls. |
| Knowledge search | Start with keyword/BM25 search over a small, approved knowledge set. | Embeddings/vector search may improve semantic retrieval but adds dependencies, indexing, and evaluation complexity. |
| Prototype storage | SQLite for local capstone development if compatible with the overall application. | Use the project’s selected relational database for a shared or production-like deployment. |
| Testing | Deterministic fixtures, schema/contract tests, mocked model adapters, and a versioned synthetic evaluation set. | Provider-backed tests can be a separate, opt-in suite because outputs, latency, and cost may vary. |

The environment was previously observed to provide **Python 3.15.2**. This does not verify that any proposed package supports that interpreter or is installed. Before selecting dependencies, check current package support and availability of compatible wheels. If key libraries do not support the available interpreter, use a stable Python version supported by the selected dependencies where available rather than forcing an incompatible install. Do not install dependencies as part of this design document.

## 11. Limitations, Assumptions, and Unresolved Technical Decisions

### Limitations

- Synthetic tickets will not capture the full diversity, ambiguity, spelling, volume, or distribution of real employee requests.
- Small capstone datasets can produce unstable per-class results; performance must be reported with test-set size and class support.
- LLM outputs can vary across runs or model versions and may be incorrect even when fluent.
- Priority and routing depend on organization-specific policies, team ownership, and support capacity that are not yet known.
- Knowledge suggestions are only as trustworthy and current as the approved content and retrieval process.
- AI recommendations do not demonstrate business benefits; baselines and an appropriately governed pilot would be needed to evaluate those.

### Assumptions

- The application will own ticket state and access control, with an employee portal and support-agent dashboard.
- A small, synthetic dataset and approved sample knowledge content can be created for capstone testing.
- Human review is available for ticket confirmation and support-agent recommendations.
- The project will favor affordable, modular components and defer real employee data and production integrations until approved.

### Unresolved technical decisions

- Which application framework, database, and deployment environment will be used?
- Which Python version and dependency versions are supported by the selected stack, especially given the observed Python 3.15.2 environment?
- Will the chatbot use a hosted LLM, local model, or a rules/FAQ-first prototype? Which model, if any, meets quality, cost, privacy, and latency needs?
- Which support-team taxonomy, priority policy, category definitions, and ticket fields will stakeholders approve?
- What knowledge content is permitted, who maintains it, and how will article freshness and access permissions be controlled?
- What synthetic dataset generation and annotation approach will be used, and who will review labels?
- Which evaluation rubric, acceptance thresholds, data-retention policy, and model/provider governance requirements apply?
- Which chatbot capabilities can be completed within the capstone timeline while preserving automated QA and human approval?

Resolve these decisions during requirements discovery and technical spikes. Until then, all components and metrics in this document remain proposals, not verified capabilities or results.
