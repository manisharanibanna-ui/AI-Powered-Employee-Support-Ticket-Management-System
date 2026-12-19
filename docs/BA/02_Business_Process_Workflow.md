# Business Process Workflow: Employee Support Ticket Management

**Workflow status:** Describes the implemented capstone prototype. Proposed future steps are identified separately and are not represented as delivered behavior.

## BPMN-style workflow

The diagram uses BPMN-style start/end events, tasks, exclusive decisions, and three swimlanes. The primary path follows the employee conversational assistant. A direct employee ticket form is also implemented; its alternative path is shown separately.

```mermaid
flowchart LR
  subgraph Employee["Employee"]
    EStart(("Start"))
    Describe["Describe IT issue"]
    Answer["Answer clarification questions"]
    Review["Review and edit ticket draft"]
    Confirm{"Confirm ticket creation?"}
    Cancel(("End: no ticket created"))
    DirectForm["Complete direct ticket form"]
    DirectSubmit["Submit direct ticket"]
  end

  subgraph SystemAI["System / AI"]
    StartConversation["Start assistant conversation"]
    Assess["Classify issue and retrieve relevant knowledge-base articles"]
    Enough{"Enough details to prepare draft?"}
    AskClarification["Ask follow-up question; show relevant article content when available"]
    BuildDraft["Prepare ticket draft from supplied details"]
    Persist["Validate and store confirmed ticket in SQLite"]
    TicketId["Return unique ticket ID"]
    Queue["List ticket in agent dashboard"]
    Suggestions["Provide category and knowledge-base suggestions"]
    SummaryDraft["Provide AI summary and response draft"]
    SafeReview["Label AI output for review; do not send or change ticket fields"]
    SaveStatus["Validate and save agent-selected status"]
    EndStored(("End: ticket stored"))
    EndManaged(("End: agent review/status action complete"))
  end

  subgraph Agent["Support Agent"]
    ViewTicket["View ticket in dashboard"]
    ReviewAI["Review category suggestion, summary, and response draft"]
    EditApprove["Edit and explicitly approve draft for manual use"]
    CopyDraft["Optionally copy approved draft for manual handling"]
    ChooseStatus["Manually select ticket status"]
  end

  EStart --> StartConversation --> Describe --> Assess --> Enough
  Enough -- "No; clarify" --> AskClarification --> Answer --> Assess
  Enough -- "Yes" --> BuildDraft --> Review --> Confirm
  Confirm -- "No" --> Cancel
  Confirm -- "Yes" --> Persist --> TicketId --> Queue --> EndStored

  EStart -. "Alternative implemented path" .-> DirectForm
  DirectForm --> DirectSubmit --> Persist

  Queue --> ViewTicket --> Suggestions --> SummaryDraft --> SafeReview --> ReviewAI
  ReviewAI --> EditApprove --> CopyDraft --> ChooseStatus --> SaveStatus --> EndManaged
  ReviewAI --> ChooseStatus
```

## Stage descriptions

1. **Start and issue description — Employee:** The employee opens the assistant and describes a synthetic IT issue in natural language.
2. **Classification, retrieval, and clarification — System / AI:** The existing classifier suggests a likely issue category, and the knowledge-base retriever looks for relevant local articles. When essential details are unclear or missing, the assistant asks follow-up questions. Retrieved content is presented as source material, not as a confirmed diagnosis or resolution. Unsupported questions are not answered with invented guidance.
3. **Draft review and confirmation — Employee:** Once the assistant has enough information to prepare a draft, it presents editable ticket fields. No ticket is created until the employee explicitly confirms. If the employee does not confirm, this assistant workflow creates no ticket.
4. **Validation and persistence — System:** The application validates the confirmed ticket, stores it in SQLite, and returns a unique ticket ID. The direct ticket form is a separate implemented alternative and submits through the ticket workflow without the conversational clarification path.
5. **Queue review — Support Agent:** The agent dashboard lists stored tickets. The queue includes AI category and knowledge-base suggestions; agents can inspect the suggestion and source guidance.
6. **Summary and response draft — System / AI:** The application provides an AI-generated summary and an editable response draft. These are suggestions for agent review. The optional Gemini provider may be used when configured; if unavailable or output is rejected, local fallback behavior is used.
7. **Human review and status update — Support Agent:** The agent reviews and may edit the response draft. The explicit approval control permits manual use and copying only; it does not send the response. The agent separately selects and saves a status from **Submitted**, **In Progress**, or **Resolved**. The system validates and persists that agent-selected status.

## Human approval and AI safety controls

- Employee confirmation is required before the assistant creates a ticket.
- AI suggestions do not create, resolve, or update tickets, and do not change authoritative ticket fields or status.
- AI-generated categories, summaries, retrieved knowledge, and response drafts require human review.
- An agent must explicitly approve a response draft for manual use. Copying is optional; the application does not send responses automatically.
- Employee messages and retrieved article text are treated as untrusted input. Prompt-injection-like or sensitive content can be blocked or suppressed; unsupported output uses local fallback or clarification rather than an invented answer.
- AI does not execute commands, change access permissions, or perform security actions.

## Implemented versus proposed workflow

The diagram shows implemented prototype behavior only. The direct employee ticket form is an implemented alternative to the conversational path. The current workflow does not provide production authentication or authorization, employee status notifications or a personalized employee ticket-history view, agent assignment or automated team routing, automated priority changes, or outbound response delivery.

Authentication and authorization, notifications, ticket assignment/routing, integrations with organizational systems, and production operational controls remain proposed future work requiring separate requirements and approval. No future steps should be interpreted as currently implemented.
