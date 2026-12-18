# Activity 05: AI-Generated Ticket Summaries and Agent Response Drafts

## Status and approach

The current implementation provides deterministic, template-based AI
assistance. It does **not** use a live LLM, external provider, or generative
model. Summary fields are assembled from ticket text and recorded impact;
response drafts use fixed wording and, when suitable, text from the existing
local knowledge base.

Every result is labeled for agent review. These outputs are suggestions, not
verified diagnoses or organization policy.

## Ticket summaries

For each ticket shown in the support-agent queue, the backend provides:

- **Reported issue:** a concise excerpt from the employee-provided description
  (or subject when no description is available).
- **Affected service:** a best-effort match against a small list of known
  device, application, and service terms. If no term is recognized, it is
  explicitly shown as unspecified.
- **Known impact:** the ticket's recorded affected-user scope and work-impact
  values, without inferring or changing either value.
- **Missing information:** basic checks for an identified service, affected
  scope, work interruption, prior troubleshooting, timing, and non-sensitive
  error text.

Confirmed tickets submitted through the employee assistant retain employee
message turns in the ticket's `conversation` field. The summary can use those
turns to identify service details and missing information. Directly submitted
tickets have no transcript unless one is explicitly supplied. Assistant
messages are not stored as ticket conversation.

An additive database initialization migration adds the optional conversation
column to existing ticket databases. Existing rows receive an empty string;
the migration does not replace existing ticket data.

## Support-agent response drafts

The response draft is prepared as the ticket queue is read. It uses up to the
existing retrieved article candidates and includes troubleshooting guidance
only when an article meets the local relevance threshold and its category
matches the ticket category. At most the first two steps and the article's
contact-support condition are included. Article IDs and titles are shown as
sources.

If no suitable article is found, the draft avoids specific troubleshooting
and asks for details needed for support review. If the service or impact
remains unclear, the draft asks a clarification question even if a general
triage article is available. The response never states that the issue has
been fixed.

Agents can edit the response in the dashboard. Editing invalidates any prior
approval. The agent must explicitly choose **Approve for manual use** before
**Copy approved draft** becomes available. Copying places the reviewed text on
the clipboard only; it does not send a message, store the approval, or change
the ticket. There is no outbound-message endpoint.

## Safety and human control

- Ticket text is treated as untrusted data and inserted into the page using
  text nodes rather than HTML.
- Inputs matching the existing prompt-injection detection patterns suppress
  both AI outputs and require manual review. This pattern check is a basic
  safeguard, not a complete injection detector.
- Summaries do not infer missing service details or impact. Response
  troubleshooting is limited to matching-category knowledge-base text.
- Retrieval scores are ranking signals, not calibrated confidence values.
- Loading the queue and generating suggestions do not change ticket status,
  category, impact, urgency, assignment, or priority.
- No response is sent automatically. Agents remain responsible for reviewing,
  editing, approving, and manually copying any draft.

## Verification

Automated checks run for this activity:

- `python -m unittest discover -s tests -v`: **29 tests passed**, covering
  existing ticket, classifier, and employee-assistant behavior plus summary
  accuracy from ticket/conversation facts, unclear information, grounded
  article use, unsupported claims, prompt-injection suppression, no automatic
  ticket changes, and migration of a pre-existing database.
- `node --test tests/agent_dashboard.test.js`: **2 tests passed**, covering
  response editing, approval before copying, no automatic send, and disabled
  controls for suppressed drafts.
- `node --check` passed for the modified dashboard and employee-assistant
  JavaScript and the dashboard test file.

These are functional tests of deterministic logic and UI controls. They do
not demonstrate generated-language quality, production performance, or
independent human approval of the knowledge base.

## Limitations

- The service identification and missing-information checks use simple keyword
  rules; they may miss synonyms, misunderstand context, or flag details that
  are already evident.
- A short excerpt is not a semantic paraphrase and may omit nuance from a long
  description.
- Knowledge retrieval may miss a useful article or rank a weak match. Agents
  must verify the article and all suggested steps before use.
- Draft approval is held only in the current page; it is not persisted or
  auditable, and the dashboard has no authentication or authorization.
- Existing tickets without a saved employee transcript cannot benefit from
  earlier conversation context.
- No live LLM, outbound messaging, model-based summary evaluation, or human
  quality review is configured or claimed.
