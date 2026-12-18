"use strict";

const ticketForm = document.querySelector("#ticket-form");
const formMessage = document.querySelector("#form-message");

function showFormMessage(message, kind) {
  formMessage.textContent = message;
  formMessage.className = `notice notice-${kind}`;
  formMessage.hidden = false;
}

ticketForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  formMessage.hidden = true;
  const submitButton = ticketForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;

  try {
    const payload = Object.fromEntries(new FormData(ticketForm).entries());
    const response = await fetch("/api/tickets", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const result = await response.json();

    if (!response.ok) {
      const fieldErrors = Object.values(result.fields || {});
      showFormMessage(
        fieldErrors.length ? fieldErrors.join(" ") : (result.error || "Ticket submission failed."),
        "error",
      );
      return;
    }

    showFormMessage(`Ticket ${result.ticket.ticket_id} was submitted successfully.`, "success");
    ticketForm.reset();
  } catch (_error) {
    showFormMessage("Could not reach the support service. Please try again.", "error");
  } finally {
    submitButton.disabled = false;
  }
});
