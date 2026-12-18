"""HTTP routes for ticket submission, health, and agent workflow."""

import sqlite3
import secrets
from datetime import datetime, timezone
from uuid import uuid4

from flask import Blueprint, current_app, jsonify, render_template, request, session
from werkzeug.exceptions import BadRequest

from .database import get_db


main = Blueprint("main", __name__)

CATEGORIES = {"hardware", "software", "network", "access", "other"}
IMPACTS = {"One user", "Several users", "Many users", "Not sure"}
URGENCIES = {"No work blocked", "Some work affected", "Work blocked", "Not sure"}
STATUSES = ("Submitted", "In Progress", "Resolved")
TEXT_LIMITS = {"subject": 120, "description": 4000}
CONVERSATION_LIMIT = 12000
ASSISTANT_SESSION_KEY = "employee_support_conversation_id"


def utc_timestamp():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def validate_ticket(payload):
    if not isinstance(payload, dict):
        return {}, {"request": "Submit ticket details as a JSON object."}

    errors = {}
    cleaned = {}
    for field, maximum in TEXT_LIMITS.items():
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            errors[field] = "This field is required."
        elif len(value.strip()) > maximum:
            errors[field] = f"Must be {maximum} characters or fewer."
        else:
            cleaned[field] = value.strip()

    conversation = payload.get("conversation", "")
    if not isinstance(conversation, str):
        errors["conversation"] = "Conversation history must be text."
    elif len(conversation) > CONVERSATION_LIMIT:
        errors["conversation"] = (
            f"Conversation history must be {CONVERSATION_LIMIT} characters or fewer."
        )
    else:
        cleaned["conversation"] = conversation.strip()

    category = payload.get("issue_category")
    if not isinstance(category, str) or category not in CATEGORIES:
        errors["issue_category"] = "Choose a valid support category."
    else:
        cleaned["issue_category"] = category

    impact = payload.get("impact")
    if not isinstance(impact, str) or impact not in IMPACTS:
        errors["impact"] = "Choose an impact option."
    else:
        cleaned["impact"] = impact

    urgency = payload.get("urgency")
    if not isinstance(urgency, str) or urgency not in URGENCIES:
        errors["urgency"] = "Choose an urgency option."
    else:
        cleaned["urgency"] = urgency
    return cleaned, errors


def persist_ticket(ticket):
    now = utc_timestamp()
    ticket_id = f"TKT-{uuid4().hex.upper()}"
    db = get_db()
    try:
        db.execute(
            """
            INSERT INTO tickets (
                ticket_id, subject, issue_category, description, conversation,
                impact, urgency, status, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, 'Submitted', ?, ?)
            """,
            (
                ticket_id,
                ticket["subject"],
                ticket["issue_category"],
                ticket["description"],
                ticket.get("conversation", ""),
                ticket["impact"],
                ticket["urgency"],
                now,
                now,
            ),
        )
        db.commit()
        created = db.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
    except sqlite3.Error:
        db.rollback()
        raise
    return dict(created)


def current_conversation_id(create=False):
    conversation_id = session.get(ASSISTANT_SESSION_KEY)
    if conversation_id is None and create:
        conversation_id = secrets.token_urlsafe(32)
        session[ASSISTANT_SESSION_KEY] = conversation_id
    return conversation_id


@main.get("/")
def employee_portal():
    return render_template("employee.html")


@main.get("/agents")
def agent_dashboard():
    return render_template("agent_dashboard.html")


@main.get("/health")
def health_check():
    try:
        get_db().execute("SELECT 1").fetchone()
    except sqlite3.Error:
        current_app.logger.exception("Database health check failed")
        return jsonify(status="unavailable", database="unavailable"), 503
    return jsonify(status="ok", database="ok"), 200


@main.post("/api/tickets")
def create_ticket():
    if not request.is_json:
        return jsonify(error="Content-Type must be application/json."), 400
    try:
        payload = request.get_json()
    except BadRequest:
        return jsonify(error="Request body must contain valid JSON."), 400

    ticket, errors = validate_ticket(payload)
    if errors:
        return jsonify(error="Please correct the ticket details.", fields=errors), 400

    try:
        created = persist_ticket(ticket)
    except sqlite3.Error:
        current_app.logger.exception("Failed to save submitted ticket")
        return jsonify(error="The ticket could not be saved. Please try again."), 500
    return jsonify(ticket=created), 201


@main.get("/api/tickets")
def list_tickets():
    try:
        rows = get_db().execute(
            "SELECT * FROM tickets ORDER BY created_at DESC, ticket_id DESC"
        ).fetchall()
    except sqlite3.Error:
        current_app.logger.exception("Failed to load the ticket queue")
        return jsonify(error="The ticket queue could not be loaded."), 500

    ai_services = current_app.extensions["ticket_ai"]
    agent_assistant = current_app.extensions["ticket_agent_assistant"]
    tickets = []
    for row in rows:
        ticket = dict(row)
        agent_assistance = agent_assistant.build(ticket)
        knowledge_articles = agent_assistance.pop("knowledge_articles")
        ticket["ai_suggestions"] = {
            "category": ai_services["classifier"].suggest(ticket["description"]),
            "knowledge_articles": knowledge_articles,
        }
        ticket["ai_assistance"] = agent_assistance
        tickets.append(ticket)
    return jsonify(tickets=tickets), 200


@main.post("/api/tickets/<ticket_id>/ai-assistance")
def generate_ticket_ai_assistance(ticket_id):
    try:
        row = get_db().execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
    except sqlite3.Error:
        current_app.logger.exception("Failed to load ticket for AI assistance")
        return jsonify(error="The ticket could not be loaded."), 500
    if row is None:
        return jsonify(error="Ticket not found."), 404

    assistant = current_app.extensions["ticket_agent_assistant"]
    assistance = assistant.build(dict(row), use_llm=True)
    assistance.pop("knowledge_articles")
    return jsonify(ticket_id=ticket_id, ai_assistance=assistance), 200


@main.patch("/api/tickets/<ticket_id>/status")
def update_ticket_status(ticket_id):
    if not request.is_json:
        return jsonify(error="Content-Type must be application/json."), 400
    try:
        payload = request.get_json()
    except BadRequest:
        return jsonify(error="Request body must contain valid JSON."), 400
    if not isinstance(payload, dict) or payload.get("status") not in STATUSES:
        return jsonify(
            error="Choose a valid ticket status.",
            allowed_statuses=list(STATUSES),
        ), 400

    try:
        db = get_db()
        cursor = db.execute(
            "UPDATE tickets SET status = ?, updated_at = ? WHERE ticket_id = ?",
            (payload["status"], utc_timestamp(), ticket_id),
        )
        if cursor.rowcount == 0:
            db.rollback()
            return jsonify(error="Ticket not found."), 404
        db.commit()
        updated = db.execute(
            "SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,)
        ).fetchone()
    except sqlite3.Error:
        current_app.logger.exception("Failed to update ticket status")
        return jsonify(error="The ticket status could not be updated."), 500
    return jsonify(ticket=dict(updated)), 200


@main.post("/api/assistant/start")
def start_employee_assistant():
    conversation_id = current_conversation_id(create=True)
    store = current_app.extensions["assistant_conversations"]
    assistant = current_app.extensions["employee_assistant"]
    with store.access(conversation_id, create=True) as state:
        result = assistant.begin(state)
    return jsonify(result), 200


@main.post("/api/assistant/message")
def send_assistant_message():
    if not request.is_json:
        return jsonify(error="Content-Type must be application/json."), 400
    try:
        payload = request.get_json()
    except BadRequest:
        return jsonify(error="Request body must contain valid JSON."), 400
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON object with a message field."), 400

    conversation_id = current_conversation_id()
    if conversation_id is None:
        return jsonify(error="Start a support conversation first."), 409
    store = current_app.extensions["assistant_conversations"]
    assistant = current_app.extensions["employee_assistant"]
    with store.access(conversation_id) as state:
        if state is None:
            return jsonify(error="This conversation has expired. Start a new one."), 409
        try:
            result = assistant.respond(state, payload.get("message"))
        except ValueError as error:
            return jsonify(error=str(error)), 400
    return jsonify(result), 200


@main.post("/api/assistant/confirm")
def confirm_assistant_draft():
    if not request.is_json:
        return jsonify(error="Content-Type must be application/json."), 400
    try:
        payload = request.get_json()
    except BadRequest:
        return jsonify(error="Request body must contain valid JSON."), 400
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON object to confirm the draft."), 400
    if payload.get("confirmed") is not True:
        return jsonify(error="Explicit confirmation is required to submit this ticket."), 400
    if not isinstance(payload.get("draft"), dict):
        return jsonify(error="A ticket draft is required."), 400

    conversation_id = current_conversation_id()
    if conversation_id is None:
        return jsonify(error="Start a support conversation first."), 409
    store = current_app.extensions["assistant_conversations"]
    with store.access(conversation_id) as state:
        if state is None or state["stage"] != "draft_review" or state["draft"] is None:
            return jsonify(error="There is no ticket draft awaiting confirmation."), 409

        ticket, errors = validate_ticket(payload["draft"])
        if errors:
            return jsonify(error="Please correct the ticket draft.", fields=errors), 400
        try:
            created = persist_ticket(ticket)
        except sqlite3.Error:
            current_app.logger.exception("Failed to save confirmed assistant ticket")
            return jsonify(error="The ticket could not be saved. Please try again."), 500
        state["stage"] = "submitted"
        state["draft"] = None

    store.clear(conversation_id)
    session.pop(ASSISTANT_SESSION_KEY, None)
    return jsonify(ticket=created, confirmed=True), 201
