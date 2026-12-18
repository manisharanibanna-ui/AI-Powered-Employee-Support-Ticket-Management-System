"""Flask application factory for the employee support ticket prototype."""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask

from .agent_assistance import TicketAgentAssistant
from .assistant import ConversationStore, RetrievalEmployeeAssistant
from .ai import (
    DEFAULT_DATASET_PATH,
    DEFAULT_KNOWLEDGE_BASE_PATH,
    build_ai_services,
)
from .database import init_app, initialize_database
from .llm import LLMGenerationService, OpenAICompatibleChatClient


load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        DATABASE=os.environ.get(
            "TICKET_DATABASE",
            str(Path(app.instance_path) / "tickets.sqlite3"),
        ),
        AI_DATASET_PATH=str(DEFAULT_DATASET_PATH),
        AI_KNOWLEDGE_BASE_PATH=str(DEFAULT_KNOWLEDGE_BASE_PATH),
        LLM_CLIENT=None,
        MAX_CONTENT_LENGTH=64 * 1024,
    )
    if test_config:
        app.config.update(test_config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    init_app(app)

    from .routes import main

    app.register_blueprint(main)
    app.extensions["ticket_ai"] = build_ai_services(
        app.config["AI_DATASET_PATH"],
        app.config["AI_KNOWLEDGE_BASE_PATH"],
    )
    llm_client = app.config["LLM_CLIENT"]
    if llm_client is None:
        llm_client = (
            OpenAICompatibleChatClient()
            if app.testing
            else OpenAICompatibleChatClient.from_environment()
        )
    llm_generation = LLMGenerationService(llm_client)
    app.extensions["llm_client"] = llm_client
    app.extensions["llm_generation"] = llm_generation
    ai_services = app.extensions["ticket_ai"]
    app.extensions["assistant_conversations"] = ConversationStore()
    app.extensions["employee_assistant"] = RetrievalEmployeeAssistant(
        ai_services["classifier"],
        ai_services["knowledge_retriever"],
        llm_generation,
    )
    app.extensions["ticket_agent_assistant"] = TicketAgentAssistant(
        ai_services["knowledge_retriever"],
        llm_generation,
    )
    with app.app_context():
        initialize_database()
    return app
