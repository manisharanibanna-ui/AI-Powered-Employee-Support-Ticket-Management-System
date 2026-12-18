"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

class FakeElement {
  constructor(tagName) {
    this.tagName = tagName;
    this.children = [];
    this.listeners = {};
    this.attributes = {};
    this.className = "";
    this.textContent = "";
    this.value = "";
    this.disabled = false;
  }

  append(...nodes) {
    this.children.push(...nodes);
  }

  replaceChildren(...nodes) {
    this.children = nodes;
  }

  replaceWith(node) {
    this.replacement = node;
  }

  addEventListener(name, callback) {
    this.listeners[name] = callback;
  }

  setAttribute(name, value) {
    this.attributes[name] = value;
  }

  click() {
    if (this.listeners.click) return this.listeners.click({ preventDefault() {} });
    return undefined;
  }
}

function loadDashboardScript(assistanceResponse = null) {
  const rootElements = new Map(
    ["#ticket-list", "#ticket-count", "#queue-message", "#refresh-tickets"].map(
      (selector) => [selector, new FakeElement("div")],
    ),
  );
  const fetchCalls = [];
  const copiedText = [];
  const context = {
    document: {
      querySelector(selector) {
        return rootElements.get(selector);
      },
      createElement(tagName) {
        return new FakeElement(tagName);
      },
    },
    navigator: {
      clipboard: {
        async writeText(text) {
          copiedText.push(text);
        },
      },
    },
    fetch: async (...args) => {
      fetchCalls.push(args);
      if (assistanceResponse && args[0].includes("/ai-assistance")) {
        return {
          ok: true,
          async json() {
            return { ai_assistance: assistanceResponse };
          },
        };
      }
      if (args[0].endsWith("/status")) {
        const { status } = JSON.parse(args[1].body);
        return {
          ok: true,
          async json() {
            return { ticket: { status } };
          },
        };
      }
      return {
        ok: true,
        async json() {
          return { tickets: [] };
        },
      };
    },
    Date,
    encodeURIComponent,
    console,
  };
  const scriptPath = path.join(
    __dirname,
    "..",
    "support_app",
    "static",
    "js",
    "agent_dashboard.js",
  );
  vm.runInNewContext(fs.readFileSync(scriptPath, "utf8"), context);
  return { context, copiedText, fetchCalls, rootElements };
}

function findByClass(root, className) {
  if (root.className === className) return root;
  for (const child of root.children) {
    const found = findByClass(child, className);
    if (found) return found;
  }
  return null;
}

function findButton(root, label) {
  for (const child of root.children) {
    if (child.tagName === "button" && child.textContent === label) return child;
    const found = findButton(child, label);
    if (found) return found;
  }
  return null;
}

test("agent can edit, approve, and explicitly copy a draft without sending it", async () => {
  const { context, copiedText, fetchCalls } = loadDashboardScript();
  const assistance = {
    summary: {
      reported_issue: "External display remains blank.",
      affected_service: "External display",
      known_impact: "Affected scope: One user. Work impact: Some work affected.",
      missing_information: ["When the issue began"],
      suppressed: false,
    },
    response_draft: {
      text: "Original AI-generated response draft.",
      requires_clarification: false,
      article: { article_id: "KB-HW-002", title: "Check an external display connection" },
      suppressed: false,
    },
  };
  const panel = context.renderAgentAssistance(assistance, "TKT-TEST");
  const editor = findByClass(panel, "ai-response-editor");
  const approve = findButton(panel, "Approve for manual use");
  const copy = findButton(panel, "Copy approved draft");
  const status = findByClass(panel, "ai-review-status");

  assert.ok(editor);
  assert.ok(approve);
  assert.ok(copy);
  assert.equal(copy.disabled, true);
  editor.value = "Edited and reviewed response.";
  editor.listeners.input();
  await approve.click();
  assert.equal(copy.disabled, false);
  assert.match(status.textContent, /not been sent/);
  assert.deepEqual(copiedText, []);

  await copy.click();
  assert.deepEqual(copiedText, ["Edited and reviewed response."]);
  assert.match(status.textContent, /not sent/);
  assert.equal(fetchCalls.length, 1);
  assert.deepEqual(fetchCalls[0], ["/api/tickets"]);
});

test("suppressed response drafts cannot be approved or copied", () => {
  const { context } = loadDashboardScript();
  const panel = context.renderAgentAssistance(
    {
      summary: {
        reported_issue: "AI summary suppressed.",
        affected_service: "Not safely identified.",
        known_impact: "Not recorded.",
        missing_information: ["Manual review"],
        suppressed: true,
      },
      response_draft: {
        text: "AI response draft suppressed.",
        requires_clarification: true,
        article: null,
        suppressed: true,
      },
    },
    "TKT-SUPPRESSED",
  );

  assert.equal(findByClass(panel, "ai-response-editor").disabled, true);
  assert.equal(findButton(panel, "Approve for manual use").disabled, true);
  assert.equal(findButton(panel, "Copy approved draft").disabled, true);
});

test("agent explicitly requests live assistance for one ticket", async () => {
  const updatedAssistance = {
    summary: {
      reported_issue: "External display remains blank.",
      affected_service: "External display",
      known_impact: "Affected scope: One user. Work impact: Some work affected.",
      missing_information: [],
      generation_mode: "live_llm",
      fallback_reason: null,
      suppressed: false,
    },
    response_draft: {
      text: "Thank you for reporting this issue.",
      requires_clarification: false,
      article: null,
      generation_mode: "live_llm",
      fallback_reason: null,
      suppressed: false,
    },
  };
  const { context, fetchCalls } = loadDashboardScript(updatedAssistance);
  const panel = context.renderAgentAssistance(
    {
      summary: updatedAssistance.summary,
      response_draft: updatedAssistance.response_draft,
    },
    "TKT-ONE",
  );
  const requestButton = findButton(panel, "Try live LLM for this ticket");

  await requestButton.click();

  assert.equal(fetchCalls[1][0], "/api/tickets/TKT-ONE/ai-assistance");
  assert.equal(fetchCalls[1][1].method, "POST");
  assert.ok(panel.replacement);
});

test("agent status control sends a manual update and reloads the queue", async () => {
  const { context, fetchCalls, rootElements } = loadDashboardScript();
  const button = new FakeElement("button");

  await context.updateStatus("TKT-TEST", "In Progress", button);

  const statusRequest = fetchCalls.find(([url]) => url.endsWith("/status"));
  assert.ok(statusRequest);
  assert.equal(statusRequest[0], "/api/tickets/TKT-TEST/status");
  assert.equal(statusRequest[1].method, "PATCH");
  assert.deepEqual(JSON.parse(statusRequest[1].body), { status: "In Progress" });
  assert.ok(
    fetchCalls.some(
      ([url], index) => url === "/api/tickets" && index > fetchCalls.indexOf(statusRequest),
    ),
  );
  assert.equal(button.disabled, false);
  assert.equal(rootElements.get("#queue-message").textContent, "");
});
