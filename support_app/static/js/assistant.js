"use strict";

const assistantMessages = document.querySelector("#assistant-messages");
const assistantArticles = document.querySelector("#assistant-articles");
const assistantMessageForm = document.querySelector("#assistant-message-form");
const assistantDraftForm = document.querySelector("#assistant-draft-form");
const assistantMessageInput = document.querySelector("#assistant-message");
const assistantDraftMessage = document.querySelector("#assistant-draft-message");
const assistantModeBadge = document.querySelector("#assistant-mode-badge");

function assistantElement(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function appendAssistantMessage(role, text, generationMode = "system") {
  const message = assistantElement(
    "article",
    `chat-message chat-message-${role}`,
  );
  message.append(
    assistantElement(
      "p",
      "chat-message-label",
      role === "assistant"
        ? generationMode === "live_llm"
          ? "Support assistant · live LLM"
          : generationMode === "fallback"
            ? "Support assistant · local fallback"
            : "Support assistant"
        : "You",
    ),
    assistantElement("p", "chat-message-text", text),
  );
  assistantMessages.append(message);
  assistantMessages.scrollTop = assistantMessages.scrollHeight;
}

function renderKnowledgeArticles(articles) {
  assistantArticles.replaceChildren();
  if (!articles || articles.length === 0) {
    assistantArticles.hidden = true;
    return;
  }
  assistantArticles.hidden = false;
  assistantArticles.append(
    assistantElement("h3", "", "Existing knowledge-base content"),
    assistantElement(
      "p",
      "assistant-notice",
      "Source text from the current local articles. This is not a confirmed diagnosis or fix.",
    ),
  );
  for (const article of articles) {
    const card = assistantElement("article", "assistant-article-card");
    card.append(
      assistantElement("p", "article-source-label", `${article.article_id} · ${article.title}`),
      assistantElement("p", "article-issue", article.issue_description),
    );
    if (article.troubleshooting_steps && article.troubleshooting_steps.length) {
      const steps = document.createElement("ol");
      for (const step of article.troubleshooting_steps) {
        steps.append(assistantElement("li", "", step));
      }
      card.append(steps);
    }
    if (article.contact_support_when) {
      card.append(assistantElement("p", "article-contact", article.contact_support_when));
    }
    if (article.limitations_or_warnings) {
      card.append(assistantElement("p", "article-warning", article.limitations_or_warnings));
    }
    assistantArticles.append(card);
  }
}

function displayDraft(draft) {
  if (!draft) return;
  assistantDraftForm.hidden = false;
  assistantMessageForm.hidden = true;
  if (assistantDraftForm.dataset.initialized === "true") return;
  assistantDraftForm.elements.subject.value = draft.subject;
  assistantDraftForm.elements.issue_category.value = draft.issue_category;
  assistantDraftForm.elements.description.value = draft.description;
  assistantDraftForm.elements.conversation.value = draft.conversation || "";
  assistantDraftForm.elements.impact.value = draft.impact;
  assistantDraftForm.elements.urgency.value = draft.urgency;
  assistantDraftForm.dataset.initialized = "true";
}

function applyAssistantResponse(response) {
  if (response.assistant_message) {
    appendAssistantMessage(
      "assistant",
      response.assistant_message,
      response.generation_mode,
    );
  }
  const fallbackMessage = fallbackReasonText(response.fallback_reason);
  if (fallbackMessage) {
    appendAssistantMessage("assistant", fallbackMessage, "system");
  }
  renderKnowledgeArticles(response.knowledge_articles);
  if (response.draft) displayDraft(response.draft);
}

function fallbackReasonText(reason) {
  const labels = {
    not_configured: "No LLM is configured; the local fallback handled this reply.",
    invalid_base_url: "The configured provider URL is invalid; the local fallback handled this reply.",
    invalid_timeout: "The configured timeout is invalid; the local fallback handled this reply.",
    invalid_credentials: "The configured API key is invalid; the local fallback handled this reply.",
    invalid_configuration: "The provider configuration is invalid; the local fallback handled this reply.",
    provider_timeout: "The LLM provider timed out; the local fallback handled this reply.",
    provider_http_error: "The LLM provider returned an error; the local fallback handled this reply.",
    provider_unavailable: "The LLM provider is unavailable; the local fallback handled this reply.",
    invalid_response: "The provider response was unusable; the local fallback handled this reply.",
    unsafe_context: "Untrusted or sensitive context was not sent to the provider.",
    output_rejected: "The generated reply did not pass safety checks; the local fallback handled this reply.",
  };
  return labels[reason] || "";
}

async function startAssistant() {
  try {
    const response = await fetch("/api/assistant/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({}),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Could not start the assistant.");

    assistantModeBadge.textContent = result.provider_configured
      ? "LLM configured · output source shown per reply"
      : result.provider_configuration_reason === "invalid_base_url"
        ? "Local fallback · invalid provider URL"
        : result.provider_configuration_reason === "invalid_timeout"
          ? "Local fallback · invalid timeout"
          : result.provider_configuration_reason === "invalid_credentials"
            ? "Local fallback · invalid API key configuration"
            : "Local fallback · no LLM configured";
    assistantMessages.replaceChildren();
    for (const message of result.messages) {
      appendAssistantMessage(
        message.role,
        message.content,
        message.generation_mode,
      );
    }
    renderKnowledgeArticles(result.knowledge_articles);
    if (result.draft) displayDraft(result.draft);
  } catch (error) {
    assistantModeBadge.textContent = "Local fallback · assistant unavailable";
    assistantMessages.replaceChildren();
    appendAssistantMessage(
      "assistant",
      error.message || "The support assistant is unavailable. Use the ticket form below.",
    );
  }
}

assistantMessageForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = assistantMessageInput.value.trim();
  if (!message) return;
  appendAssistantMessage("user", message);

  const sendButton = document.querySelector("#assistant-send");
  sendButton.disabled = true;
  assistantMessageInput.disabled = true;
  try {
    const response = await fetch("/api/assistant/message", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Your message could not be processed.");
    applyAssistantResponse(result);
    assistantMessageInput.value = "";
  } catch (error) {
    appendAssistantMessage(
      "assistant",
      error.message || "The support assistant is unavailable. Please try again.",
    );
  } finally {
    sendButton.disabled = false;
    assistantMessageInput.disabled = false;
    if (!assistantDraftForm.hidden) {
      assistantMessageInput.disabled = true;
    } else {
      assistantMessageInput.focus();
    }
  }
});

assistantDraftForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  assistantDraftMessage.hidden = true;
  const confirmButton = document.querySelector("#assistant-confirm");
  confirmButton.disabled = true;
  const draft = Object.fromEntries(new FormData(assistantDraftForm).entries());

  try {
    const response = await fetch("/api/assistant/confirm", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ confirmed: true, draft }),
    });
    const result = await response.json();
    if (!response.ok) {
      const errors = Object.values(result.fields || {});
      assistantDraftMessage.textContent = errors.length
        ? errors.join(" ")
        : (result.error || "The ticket could not be submitted.");
      assistantDraftMessage.className = "notice notice-error";
      assistantDraftMessage.hidden = false;
      return;
    }

    assistantDraftForm.hidden = true;
    appendAssistantMessage(
      "assistant",
      `Your ticket was submitted after confirmation. Ticket ID: ${result.ticket.ticket_id}.`,
    );
  } catch (_error) {
    assistantDraftMessage.textContent = "Could not reach support. Your draft has not been submitted.";
    assistantDraftMessage.className = "notice notice-error";
    assistantDraftMessage.hidden = false;
  } finally {
    confirmButton.disabled = false;
  }
});

startAssistant();
