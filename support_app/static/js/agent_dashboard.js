"use strict";

const ticketList = document.querySelector("#ticket-list");
const ticketCount = document.querySelector("#ticket-count");
const queueMessage = document.querySelector("#queue-message");
const statuses = ["Submitted", "In Progress", "Resolved"];

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function renderTicket(ticket) {
  const card = element("article", "ticket-card");
  const header = element("div", "ticket-card-header");
  const titleBlock = element("div");
  titleBlock.append(
    element("p", "ticket-id", ticket.ticket_id),
    element("h3", "ticket-title", ticket.subject),
  );
  const currentStatus = element("span", "ticket-meta-status", ticket.status);
  header.append(titleBlock, currentStatus);

  const description = element("p", "ticket-description", ticket.description);
  const metadata = element("p", "ticket-meta");
  metadata.append(
    element("span", "", ticket.issue_category),
    element("span", "", `Impact: ${ticket.impact}`),
    element("span", "", `Work: ${ticket.urgency}`),
    element("span", "", `Created: ${new Date(ticket.created_at).toLocaleString()}`),
  );

  const suggestions = renderAiSuggestions(ticket.ai_suggestions);
  const assistance = renderAgentAssistance(ticket.ai_assistance, ticket.ticket_id);
  const form = element("form", "ticket-status-form");
  const label = element("label", "");
  label.htmlFor = `status-${ticket.ticket_id}`;
  label.textContent = "Update status";
  const select = element("select");
  select.id = `status-${ticket.ticket_id}`;
  select.setAttribute("aria-label", `Status for ${ticket.ticket_id}`);
  for (const status of statuses) {
    const option = element("option", "", status);
    option.value = status;
    option.selected = status === ticket.status;
    select.append(option);
  }
  const button = element("button", "button button-secondary", "Save status");
  button.type = "submit";
  form.append(label, select, button);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    updateStatus(ticket.ticket_id, select.value, button);
  });

  card.append(header, description, metadata, suggestions, assistance, form);
  return card;
}

function renderAgentAssistance(assistance, ticketId) {
  const section = element("section", "ai-agent-assistance");
  section.setAttribute("aria-label", "AI-generated summary and response draft");
  const generateButton = element(
    "button",
    "button button-secondary",
    "Try live LLM for this ticket",
  );
  generateButton.type = "button";
  generateButton.addEventListener("click", () => {
    return generateTicketAssistance(ticketId, section, generateButton);
  });
  section.append(generateButton);

  const summary = assistance.summary;
  const summaryPanel = element("div", "ai-summary-panel");
  summaryPanel.append(
    element(
      "p",
      "ai-label",
      `AI-generated ticket summary · ${generationLabel(summary.generation_mode)} · review required`,
    ),
    element("p", "ai-assistance-field", `Reported issue: ${summary.reported_issue}`),
    element("p", "ai-assistance-field", `Affected service: ${summary.affected_service}`),
    element("p", "ai-assistance-field", `Known impact: ${summary.known_impact}`),
  );
  const missing = element("p", "ai-assistance-field");
  missing.textContent = summary.missing_information.length
    ? `Missing information: ${summary.missing_information.join("; ")}`
    : "Missing information: None identified by the basic checks.";
  summaryPanel.append(missing);
  const summaryReason = fallbackReasonLabel(summary.fallback_reason);
  if (summaryReason) summaryPanel.append(element("p", "ai-detail", summaryReason));
  if (summary.suppressed) {
    summaryPanel.append(
      element("p", "ai-warning", "AI summary was suppressed. Review the original ticket manually."),
    );
  }

  const draft = assistance.response_draft;
  const responsePanel = element("div", "ai-response-panel");
  responsePanel.append(
    element(
      "p",
      "ai-label",
      `AI-generated response draft · ${generationLabel(draft.generation_mode)} · not sent`,
    ),
    element(
      "p",
      "ai-disclaimer",
      draft.requires_clarification
        ? "Evidence is insufficient for specific troubleshooting; this draft asks for clarification."
        : "Review and edit this draft. Guidance is limited to the cited existing knowledge article.",
    ),
  );
  const reason = fallbackReasonLabel(draft.fallback_reason);
  if (reason) responsePanel.append(element("p", "ai-detail", reason));
  if (draft.article) {
    responsePanel.append(
      element(
        "p",
        "ai-detail",
        `Knowledge-base source: ${draft.article.article_id} · ${draft.article.title}`,
      ),
    );
  }

  const editor = element("textarea", "ai-response-editor");
  editor.id = `response-draft-${ticketId}`;
  editor.setAttribute("aria-label", `Edit AI response draft for ${ticketId}`);
  editor.value = draft.text;
  editor.disabled = draft.suppressed;

  const controls = element("div", "ai-response-controls");
  const approveButton = element("button", "button button-secondary", "Approve for manual use");
  approveButton.type = "button";
  approveButton.disabled = draft.suppressed;
  const copyButton = element("button", "button button-primary", "Copy approved draft");
  copyButton.type = "button";
  copyButton.disabled = true;
  const reviewStatus = element("p", "ai-review-status", "Not approved. This draft will not be sent.");
  reviewStatus.setAttribute("role", "status");
  reviewStatus.setAttribute("aria-live", "polite");

  let approvedText = null;
  editor.addEventListener("input", () => {
    approvedText = null;
    copyButton.disabled = true;
    reviewStatus.textContent = "Draft edited. Review and approve it before copying.";
  });
  approveButton.addEventListener("click", () => {
    const editedText = editor.value.trim();
    if (!editedText) {
      reviewStatus.textContent = "A blank response cannot be approved.";
      return;
    }
    approvedText = editedText;
    copyButton.disabled = false;
    reviewStatus.textContent = "Approved for manual use only. The response has not been sent.";
  });
  copyButton.addEventListener("click", async () => {
    if (approvedText === null || approvedText !== editor.value.trim()) {
      copyButton.disabled = true;
      reviewStatus.textContent = "Approve the current draft before copying it.";
      return;
    }
    try {
      await navigator.clipboard.writeText(approvedText);
      reviewStatus.textContent = "Approved draft copied. It was not sent to the employee.";
    } catch (_error) {
      reviewStatus.textContent = "Clipboard access failed. Select and copy the reviewed text manually.";
    }
  });
  controls.append(approveButton, copyButton);
  responsePanel.append(editor, controls, reviewStatus);
  section.append(summaryPanel, responsePanel);
  return section;
}

async function generateTicketAssistance(ticketId, section, button) {
  button.disabled = true;
  queueMessage.textContent = "Requesting ticket summary and response draft…";
  try {
    const response = await fetch(
      `/api/tickets/${encodeURIComponent(ticketId)}/ai-assistance`,
      { method: "POST" },
    );
    const result = await response.json();
    if (!response.ok) {
      throw new Error(result.error || "Could not generate ticket assistance.");
    }
    section.replaceWith(renderAgentAssistance(result.ai_assistance, ticketId));
    queueMessage.textContent = "AI assistance refreshed. Review before use.";
  } catch (error) {
    queueMessage.textContent = error.message || "Could not generate ticket assistance.";
  } finally {
    button.disabled = false;
  }
}

function generationLabel(mode) {
  return mode === "live_llm" ? "live LLM" : "local fallback";
}

function fallbackReasonLabel(reason) {
  const labels = {
    not_configured: "No LLM configured; using the local template.",
    not_requested: "Live LLM generation has not been requested; showing the local template.",
    invalid_base_url: "The configured provider URL is invalid; using the local template.",
    invalid_timeout: "The configured timeout is invalid; using the local template.",
    invalid_credentials: "The configured API key is invalid; using the local template.",
    invalid_configuration: "The provider configuration is invalid; using the local template.",
    provider_timeout: "The provider timed out; using the local template.",
    provider_http_error: "The provider returned an error; using the local template.",
    provider_unavailable: "The provider is unavailable; using the local template.",
    invalid_response: "The provider response was unusable; using the local template.",
    unsafe_context: "Untrusted or sensitive context was not sent to the provider.",
    unsafe_input: "Untrusted or sensitive ticket text requires manual review.",
    output_rejected: "The generated output did not pass safety checks; using the local template.",
  };
  return labels[reason] || "";
}

function renderAiSuggestions(suggestions) {
  const section = element("section", "ai-recommendations");
  section.setAttribute("aria-label", "AI suggestions for agent review");
  section.append(
    element("p", "ai-label", "AI suggestions · agent review required"),
    element(
      "p",
      "ai-disclaimer",
      "Suggestions do not change ticket fields or status. Review before use.",
    ),
  );

  const category = suggestions.category;
  const categoryText = category.category
    ? `Category suggestion: ${category.category[0].toUpperCase()}${category.category.slice(1)}`
    : "No category suggestion; request clarification.";
  section.append(element("p", "ai-category", categoryText));
  if (category.category) {
    section.append(
      element(
        "p",
        "ai-detail",
        `Uncalibrated confidence estimate: ${(category.confidence * 100).toFixed(1)}%.`,
      ),
    );
  }
  if (category.requires_clarification) {
    section.append(element("p", "ai-detail", category.reason));
  }

  const articles = suggestions.knowledge_articles || [];
  section.append(element("p", "ai-subheading", "Knowledge article suggestions"));
  if (articles.length === 0) {
    section.append(element("p", "ai-detail", "No strong article match. Review the knowledge base manually."));
  } else {
    const list = element("ul", "ai-article-list");
    for (const article of articles) {
      const item = element("li");
      item.append(
        element("strong", "", `${article.article_id} · ${article.title}`),
        element("span", "ai-detail", article.issue_description),
        element(
          "span",
          "ai-similarity",
          `Text similarity: ${article.relevance_score.toFixed(3)} (ranking signal, not confidence).`,
        ),
      );
      const details = element("details", "ai-article-details");
      details.append(element("summary", "", "Review article guidance"));
      const steps = element("ul", "ai-steps");
      for (const step of article.troubleshooting_steps) {
        steps.append(element("li", "", step));
      }
      details.append(steps);
      if (article.contact_support_when) {
        details.append(
          element("p", "ai-detail", article.contact_support_when),
        );
      }
      if (article.limitations_or_warnings) {
        details.append(
          element("p", "ai-warning", article.limitations_or_warnings),
        );
      }
      item.append(details);
      list.append(item);
    }
    section.append(list);
  }
  return section;
}

async function loadTickets() {
  queueMessage.textContent = "Loading…";
  try {
    const response = await fetch("/api/tickets");
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not load tickets.");

    ticketCount.textContent = String(result.tickets.length);
    ticketList.replaceChildren();
    if (result.tickets.length === 0) {
      ticketList.append(element("p", "empty-state", "No tickets have been submitted yet."));
    } else {
      for (const ticket of result.tickets) ticketList.append(renderTicket(ticket));
    }
    queueMessage.textContent = "";
  } catch (error) {
    queueMessage.textContent = error.message || "Could not load the ticket queue.";
    ticketList.replaceChildren();
  }
}

async function updateStatus(ticketId, status, button) {
  button.disabled = true;
  queueMessage.textContent = "";
  try {
    const response = await fetch(`/api/tickets/${encodeURIComponent(ticketId)}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not update ticket status.");
    queueMessage.textContent = `${ticketId} updated to ${result.ticket.status}.`;
    await loadTickets();
  } catch (error) {
    queueMessage.textContent = error.message || "Could not update ticket status.";
  } finally {
    button.disabled = false;
  }
}

document.querySelector("#refresh-tickets").addEventListener("click", loadTickets);
loadTickets();
