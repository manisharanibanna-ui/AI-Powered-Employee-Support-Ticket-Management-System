# Stakeholder Analysis and AI Governance

**Status:** Governance description for the current capstone prototype. No real stakeholder names, organizational policies, approvals, or assigned owners are established.

## 1. Stakeholder identification

| Stakeholder | Role in this project | Implementation status |
|---|---|---|
| Employees/requesters | Describe IT issues, answer clarification questions, review and edit ticket drafts, and explicitly confirm ticket submission. | Identified and supported by the employee portal and assistant. |
| Support agents | View submitted tickets, review AI suggestions and drafts, edit drafts for manual use, and update ticket status. | Identified and supported by the agent dashboard. |
| Support team lead/manager | Proposed to oversee support operations, validate procedures, review escalations, and approve operational policies or targets. | Proposed organizational role; no named owner or approval authority is configured. |
| IT administrator/system owner | Proposed to operate the application, manage configuration and provider settings, maintain the database and knowledge base, and respond to system incidents. | Proposed organizational role; no named owner or production administration arrangement is configured. |
| Project development and QA team | Implement and test the prototype, document behavior, and report actual test and limitation evidence. | Identified project team role in this capstone. No individual names or formal project responsibilities are assumed. |

Other potential stakeholders, such as information security, privacy, compliance, and platform owners, may need involvement for future deployment. Their inclusion does not establish that they participated or approved the prototype.

## 2. Power-interest stakeholder matrix

The positions below describe likely attention and influence for a future review. They are a planning aid, not a confirmed organizational assessment.

| Stakeholder | Interest | Power/authority | Proposed engagement |
|---|---|---|---|
| Employees/requesters | High | Low in the current prototype | Provide usable issue details and feedback; retain approval over their submitted ticket. |
| Support agents | High | High for ticket workflow decisions | Use the dashboard, review AI output, manually manage status, and raise unsafe or unclear results. |
| Support team lead/manager | High | Proposed high operational authority | To be engaged for future policy, escalation, staffing, service targets, and operational acceptance. |
| IT administrator/system owner | High | Proposed high technical authority | To be engaged for deployment, provider configuration, database, logs, maintenance, and incident response. |
| Project development and QA team | High | High for prototype implementation and evidence | Maintain working code, tests, and documentation and report verified results and limitations. |

Potential security, privacy, and compliance stakeholders should be included before real employee data or an external LLM is used in a production process. That arrangement remains proposed.

## 3. Stakeholder responsibilities and expectations

### Employees/requesters

- Enter only synthetic or explicitly authorized, non-sensitive information.
- Provide enough issue detail for relevant clarification and draft generation.
- Review and edit the proposed ticket.
- Explicitly confirm ticket creation.
- Understand that retrieved article content and AI responses are suggestions, not a confirmed diagnosis or resolution.

### Support agents

- Review submitted ticket fields and the agent dashboard.
- Review category suggestions, summaries, knowledge-base articles, and response drafts.
- Edit and approve response drafts for manual use only.
- Manually select and save a supported ticket status.
- Escalate unsafe, unsupported, or unclear AI output instead of sending or relying on it as verified guidance.

### Support team lead/manager — proposed

- Validate future operational procedures and support boundaries.
- Define escalation ownership and service-management expectations if the prototype is deployed.
- Review recurring failures or inappropriate AI behavior.
- Approve organizational KPI targets and operational acceptance only after baselines and policy decisions are established.

### IT administrator/system owner — proposed

- Manage environment configuration and provider credentials without exposing secrets.
- Maintain the SQLite/database environment and application configuration.
- Preserve human controls and safe fallback behavior during maintenance.
- Operate future monitoring, backup, incident, and restoration arrangements.

### Project development and QA team

- Preserve the implemented workflow and security boundaries.
- Use synthetic data and mocked LLM responses for repeatable tests.
- Report actual test results and known limitations.
- Avoid claiming a live provider or business benefit unless independently verified.

## 4. RACI matrix

Key: **R** = Responsible, **A** = Accountable, **C** = Consulted, **I** = Informed.

| Activity | Employee | Support agent | Support team lead/manager — proposed | IT administrator/system owner — proposed | Development and QA team |
|---|---|---|---|---|---|
| Ticket submission | R, A for confirmation | I | I | I | C |
| Ticket review | I | R, A | C, I | I | C |
| AI suggestion review | I | R, A for manual review | C, I | C for technical issues | C |
| Ticket status updates | I | R, A | C, I | I | C |
| AI safety and incident handling | C for unsafe employee input | R for unsafe draft escalation | A, proposed | R, C, proposed | R, C |
| System maintenance | I | C | C, proposed | R, A, proposed | R, C |

The RACI reflects the capstone implementation. The support lead and system owner roles are proposed, so their Accountable assignments are not confirmed organizational appointments.

## 5. AI governance

### Human review and approval

- AI categorization, summaries, knowledge suggestions, and response drafts are advisory.
- The employee reviews and explicitly confirms an assistant-generated ticket draft before ticket creation.
- The support agent reviews and may edit a response draft.
- The agent must approve a draft for manual use before copying it.
- Draft approval and copying do not send a response or update ticket fields.
- Agents, not the AI, explicitly update ticket status.

### Prompt injection risks

Employee messages and retrieved knowledge-base content are treated as untrusted input. The application checks prompt-injection patterns and blocks employee attempts to reveal prompts, credentials, internal configuration, or other tickets. Ticket and article text may be suppressed if it contains injection-like instructions.

Prompt-injection detection is pattern-based and should not be presented as a complete defense. It is a capstone control, not a substitute for production security review.

### Sensitive data protection

The prototype provides safety guidance to avoid names, employee identifiers, passwords, codes, and confidential information. It detects selected sensitive-content patterns and may prevent those inputs from being sent to the LLM.

No real employee information or credentials should be used in tests or demonstrations. API credentials are read from environment configuration and are not included in prompts or approved test reports. The system has no established production privacy or retention policy.

### Hallucinations and unsupported answers

The assistant does not claim unsupported troubleshooting solutions and states when no relevant knowledge article is found. Knowledge articles are labeled as source suggestions rather than confirmed diagnoses.

Ticket summaries use supplied ticket text or controlled local fields. Unsupported live summary output is rejected. Agent response drafts use existing article guidance or ask for clarification instead of inventing a fix. A draft must not claim that an issue is fixed or resolved without separate confirmation.

### LLM failure and fallback

The optional Google Gemini integration uses an OpenAI-compatible adapter. Missing configuration, invalid configuration, provider timeout, provider error, invalid response, unsafe input, or rejected output can result in a clearly labeled local fallback. The application does not pretend that live LLM output succeeded if fallback is used.

Intermittent live Gemini response-draft timeouts are a known implementation limitation. The fallback remains available, but consistent live provider reliability has not been established.

### Accountability and escalation

- The employee is accountable for reviewing and confirming the submitted ticket draft.
- The support agent is accountable for reviewing AI suggestions, any response text, and manual status updates.
- The application is accountable for validation, persistence, presentation, and applying fallback or safety controls.
- The AI is advisory and must not independently create, resolve, update, assign, or send.
- Unsafe or unsupported output should be escalated for human review rather than sent or acted on.
- AI safety incidents, provider outages, and provider configuration errors should be escalated to the proposed system owner and support lead/manager. No real incident-response or escalation owner is currently assigned.

## 6. Decision rights

| Action | Employee | Application/system | AI assistant | Support agent |
|---|---|---|---|---|
| Describe and clarify issue | Initiates and answers | Records/transiently maintains session and validates input | May ask follow-up questions and suggest category/article content | No direct action at this stage |
| Review draft | Has explicit review/edit control | Presents and validates draft | Prepares draft; cannot submit it | No direct action at this stage |
| Confirm ticket creation | Must explicitly confirm assistant draft | Persists validated ticket and generates ID | No authority to create or confirm | No direct action at this stage |
| Submit direct ticket | Initiates and submits | Validates and persists ticket | No authority to submit | No direct action at this stage |
| Categorize ticket | May review/change draft category | Stores employee-confirmed category; does not replace it autonomously | May recommend a category | May review suggestion; no automatic field change |
| Generate summary/draft | No direct authority | Requests or renders assistance and applies safety/fallback rules | May generate advisory output | Reviews and edits |
| Approve response draft | No direct authority | Enables copy only after explicit approval and validation | No authority to approve or send | Has explicit edit/approval control for manual use |
| Send employee response | No implementation for direct sending | Does not send automatically | No authority to send | Could use copied text outside the application; no outbound send feature exists |
| Update ticket status | No direct authority | Validates and persists a manual status request | No authority to change status | Has explicit status-selection authority |
| Configure provider or maintain system | No direct authority | Runs the application | No administrative authority | No direct authority |

## 7. Implemented controls versus proposed governance

### Implemented in the prototype

- Employee confirmation before assistant ticket creation.
- Editable drafts and explicit employee control.
- Local and optional LLM-generated content labeled for review.
- Prompt-injection and sensitive-content checks in defined paths.
- Local fallback and unsafe-output rejection in the LLM workflow.
- Agent review and approval controls for response drafts.
- Copy-only draft handling with no outbound response.
- Manual agent status updates with backend validation.
- Synthetic test data and mocked LLM tests.
- GitHub Actions test automation and ignored local environment secrets.

### Proposed organizational governance

- Named sponsor, system owner, support lead, security/privacy/compliance roles, and incident owners.
- Approved organizational policies for data use, retention, security, access, and escalation.
- Production authentication and role-based authorization.
- Monitoring, backup, incident-response, change-management, and availability processes.
- Staff training, support procedures, service targets, KPI baselines, and formal acceptance.
- Integration with organizational identity, ticketing, knowledge, notification, or asset systems.
- Formal approval to process real employee data or external LLM provider data.

These proposed arrangements are not implemented or approved by this document.
