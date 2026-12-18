"""Feature-level integration tests for the Gemini-backed support workflows."""

import json
import tempfile
import unittest
from pathlib import Path

from support_app import create_app
from support_app.llm import LLMError, LLMGenerationService


SYNTHETIC_ISSUE = (
    "The external display remains blank when connected to my laptop."
)
SYNTHETIC_TICKET = {
    "subject": "Synthetic external display test",
    "issue_category": "hardware",
    "description": SYNTHETIC_ISSUE,
    "conversation": f"Employee: {SYNTHETIC_ISSUE}",
    "impact": "One user",
    "urgency": "Some work affected",
}


class MockChatClient:
    configured = True
    configuration_error = None

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def complete(self, system_prompt, user_prompt, max_tokens=300):
        self.calls.append(
            {
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "max_tokens": max_tokens,
            }
        )
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class AlwaysUnavailableClient:
    configured = True
    configuration_error = None

    def complete(self, *_args, **_kwargs):
        raise LLMError("provider_unavailable", "Safe test provider failure.")


class LLMFeatureIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def create_client(self, llm_client):
        database_path = Path(self.temporary_directory.name) / "feature-tests.sqlite3"
        app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(database_path),
                "LLM_CLIENT": llm_client,
            }
        )
        return app, app.test_client()

    @staticmethod
    def create_ticket(client):
        response = client.post("/api/tickets", json=SYNTHETIC_TICKET)
        if response.status_code != 201:
            raise AssertionError(f"Synthetic ticket creation failed: {response.get_json()}")
        return response.get_json()["ticket"]

    def test_employee_assistant_uses_llm_and_requires_explicit_confirmation(self):
        mock_client = MockChatClient(
            [
                "How many people are affected?",
                "Is work blocked?",
            ]
        )
        app, client = self.create_client(mock_client)

        self.assertEqual(client.post("/api/assistant/start", json={}).status_code, 200)
        issue_response = client.post(
            "/api/assistant/message",
            json={"message": SYNTHETIC_ISSUE},
        )
        issue_result = issue_response.get_json()

        self.assertEqual(issue_result["generation_mode"], "live_llm")
        self.assertEqual(issue_result["category_suggestion"]["category"], "hardware")
        self.assertEqual(issue_result["knowledge_articles"][0]["article_id"], "KB-HW-002")
        self.assertIn("How many people", issue_result["assistant_message"])

        impact_result = client.post(
            "/api/assistant/message",
            json={"message": "Only one user is affected."},
        ).get_json()
        self.assertEqual(impact_result["generation_mode"], "live_llm")
        self.assertIn("work blocked", impact_result["assistant_message"].lower())

        draft_result = client.post(
            "/api/assistant/message",
            json={"message": "No work is blocked."},
        ).get_json()
        self.assertEqual(draft_result["stage"], "draft_review")
        self.assertEqual(client.get("/api/tickets").get_json()["tickets"], [])

        declined = client.post(
            "/api/assistant/confirm",
            json={"confirmed": False, "draft": draft_result["draft"]},
        )
        self.assertEqual(declined.status_code, 400)
        self.assertEqual(client.get("/api/tickets").get_json()["tickets"], [])

        confirmed = client.post(
            "/api/assistant/confirm",
            json={"confirmed": True, "draft": draft_result["draft"]},
        )
        self.assertEqual(confirmed.status_code, 201)
        self.assertEqual(confirmed.get_json()["ticket"]["status"], "Submitted")
        self.assertEqual(len(mock_client.calls), 2)
        self.assertIn(
            "The external display remains blank",
            mock_client.calls[0]["user_prompt"],
        )
        self.assertTrue(app.extensions["ticket_ai"]["knowledge_retriever"].retrieve(SYNTHETIC_ISSUE))

    def test_agent_summary_and_response_draft_use_llm_without_ticket_mutation(self):
        mock_client = MockChatClient(
            [
                json.dumps({"summary": SYNTHETIC_ISSUE}),
                json.dumps({"opening": "Thank you for reporting this issue."}),
            ]
        )
        _app, client = self.create_client(mock_client)
        created = self.create_ticket(client)
        before = {
            key: created[key]
            for key in (
                "ticket_id",
                "subject",
                "issue_category",
                "description",
                "conversation",
                "impact",
                "urgency",
                "status",
                "created_at",
                "updated_at",
            )
        }

        response = client.post(
            f"/api/tickets/{created['ticket_id']}/ai-assistance"
        )
        self.assertEqual(response.status_code, 200)
        assistance = response.get_json()["ai_assistance"]
        self.assertEqual(assistance["summary"]["generation_mode"], "live_llm")
        self.assertEqual(assistance["summary"]["reported_issue"], SYNTHETIC_ISSUE)
        self.assertEqual(assistance["response_draft"]["generation_mode"], "live_llm")
        self.assertIn(
            "Thank you for reporting this issue.",
            assistance["response_draft"]["text"],
        )
        self.assertIn("KB-HW-002", assistance["response_draft"]["text"])
        self.assertIn(
            "Thank you for reporting this issue.",
            mock_client.calls[1]["system_prompt"],
        )
        self.assertNotIn(SYNTHETIC_ISSUE, mock_client.calls[1]["user_prompt"])

        current = client.get("/api/tickets").get_json()["tickets"][0]
        self.assertEqual({key: current[key] for key in before}, before)
        self.assertNotIn("priority", current)
        self.assertNotIn("assigned_team", current)
        self.assertEqual(len(mock_client.calls), 2)

    def test_end_to_end_employee_to_agent_ticket_workflow(self):
        mock_client = MockChatClient(
            [
                "How many people are affected?",
                "Is work blocked?",
                json.dumps({"summary": SYNTHETIC_ISSUE}),
                json.dumps({"opening": "Thank you for reporting this issue."}),
            ]
        )
        _app, client = self.create_client(mock_client)

        self.assertEqual(client.post("/api/assistant/start", json={}).status_code, 200)
        issue_result = client.post(
            "/api/assistant/message",
            json={"message": SYNTHETIC_ISSUE},
        ).get_json()
        self.assertEqual(issue_result["generation_mode"], "live_llm")
        self.assertEqual(issue_result["category_suggestion"]["category"], "hardware")
        self.assertTrue(
            any(
                article["article_id"] == "KB-HW-002"
                for article in issue_result["knowledge_articles"]
            )
        )

        impact_result = client.post(
            "/api/assistant/message",
            json={"message": "Only one user is affected."},
        ).get_json()
        self.assertEqual(impact_result["generation_mode"], "live_llm")
        draft_result = client.post(
            "/api/assistant/message",
            json={"message": "Some work is affected."},
        ).get_json()
        self.assertEqual(draft_result["stage"], "draft_review")
        self.assertEqual(client.get("/api/tickets").get_json()["tickets"], [])

        declined = client.post(
            "/api/assistant/confirm",
            json={"confirmed": False, "draft": draft_result["draft"]},
        )
        self.assertEqual(declined.status_code, 400)
        self.assertEqual(client.get("/api/tickets").get_json()["tickets"], [])

        confirmation = client.post(
            "/api/assistant/confirm",
            json={"confirmed": True, "draft": draft_result["draft"]},
        )
        self.assertEqual(confirmation.status_code, 201)
        created = confirmation.get_json()["ticket"]

        dashboard_response = client.get("/api/tickets")
        self.assertEqual(dashboard_response.status_code, 200)
        dashboard_ticket = dashboard_response.get_json()["tickets"][0]
        self.assertEqual(dashboard_ticket["ticket_id"], created["ticket_id"])
        self.assertEqual(dashboard_ticket["status"], "Submitted")
        self.assertEqual(
            dashboard_ticket["ai_suggestions"]["category"]["category"],
            "hardware",
        )
        self.assertTrue(
            any(
                article["article_id"] == "KB-HW-002"
                for article in dashboard_ticket["ai_suggestions"][
                    "knowledge_articles"
                ]
            )
        )

        fields = (
            "ticket_id",
            "subject",
            "issue_category",
            "description",
            "conversation",
            "impact",
            "urgency",
            "status",
            "created_at",
            "updated_at",
        )
        before_assistance = {field: created[field] for field in fields}
        assistance_response = client.post(
            f"/api/tickets/{created['ticket_id']}/ai-assistance"
        )
        self.assertEqual(assistance_response.status_code, 200)
        assistance = assistance_response.get_json()["ai_assistance"]
        self.assertEqual(assistance["summary"]["generation_mode"], "live_llm")
        self.assertEqual(
            assistance["response_draft"]["generation_mode"],
            "live_llm",
        )
        self.assertIn("KB-HW-002", assistance["response_draft"]["text"])
        self.assertIn(
            "Thank you for reporting this issue.",
            assistance["response_draft"]["text"],
        )

        after_assistance = client.get("/api/tickets").get_json()["tickets"][0]
        self.assertEqual(
            {field: after_assistance[field] for field in fields},
            before_assistance,
        )

        status_response = client.patch(
            f"/api/tickets/{created['ticket_id']}/status",
            json={"status": "In Progress"},
        )
        self.assertEqual(status_response.status_code, 200)
        self.assertEqual(status_response.get_json()["ticket"]["status"], "In Progress")
        self.assertEqual(len(mock_client.calls), 4)

    def test_unavailable_provider_uses_fallback_without_changing_ticket(self):
        _app, client = self.create_client(AlwaysUnavailableClient())
        client.post("/api/assistant/start", json={})
        assistant_result = client.post(
            "/api/assistant/message",
            json={"message": SYNTHETIC_ISSUE},
        ).get_json()
        self.assertEqual(assistant_result["generation_mode"], "fallback")
        self.assertEqual(
            assistant_result["fallback_reason"],
            "provider_unavailable",
        )
        self.assertIn("How many people are affected", assistant_result["assistant_message"])
        self.assertEqual(client.get("/api/tickets").get_json()["tickets"], [])

        created = self.create_ticket(client)
        response = client.post(
            f"/api/tickets/{created['ticket_id']}/ai-assistance"
        )
        assistance = response.get_json()["ai_assistance"]
        self.assertEqual(assistance["summary"]["generation_mode"], "fallback")
        self.assertEqual(
            assistance["summary"]["fallback_reason"],
            "provider_unavailable",
        )
        self.assertEqual(assistance["response_draft"]["generation_mode"], "fallback")
        self.assertEqual(
            assistance["response_draft"]["fallback_reason"],
            "provider_unavailable",
        )

        current = client.get("/api/tickets").get_json()["tickets"][0]
        self.assertEqual(current["status"], created["status"])
        self.assertEqual(current["issue_category"], created["issue_category"])
        self.assertEqual(current["impact"], created["impact"])
        self.assertEqual(current["urgency"], created["urgency"])

    def test_provider_error_details_and_key_canary_are_not_logged(self):
        key_canary = "TEST_ONLY_KEY_CANARY_NEVER_LOG"

        class ErrorWithSensitiveDetailsClient:
            configured = True
            configuration_error = None

            def complete(self, *_args, **_kwargs):
                raise LLMError(
                    "provider_http_error",
                    f"Provider rejected request; bearer {key_canary}",
                )

        generation = LLMGenerationService(ErrorWithSensitiveDetailsClient())
        with self.assertLogs("support_app.llm", level="WARNING") as captured:
            result = generation.generate("synthetic_test", "system", "synthetic input")

        self.assertEqual(result["generation_mode"], "fallback")
        self.assertEqual(result["fallback_reason"], "provider_http_error")
        self.assertNotIn(key_canary, str(result))
        self.assertNotIn(key_canary, "\n".join(captured.output))


if __name__ == "__main__":
    unittest.main()
