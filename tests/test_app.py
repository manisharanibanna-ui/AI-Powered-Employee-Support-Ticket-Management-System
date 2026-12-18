"""Automated tests for the core ticket workflow."""

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from support_app import create_app


SAMPLE_TICKET = {
    "subject": "Synthetic laptop display issue",
    "issue_category": "hardware",
    "description": "A synthetic example: the external display remains blank.",
    "impact": "One user",
    "urgency": "Some work affected",
}


class TicketWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        database_path = Path(self.temporary_directory.name) / "test.sqlite3"
        self.app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(database_path),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self):
        self.temporary_directory.cleanup()

    def create_ticket(self):
        return self.client.post(
            "/api/tickets",
            data=json.dumps(SAMPLE_TICKET),
            content_type="application/json",
        )

    def test_health_endpoint_checks_database(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok", "database": "ok"})

    def test_ticket_creation_returns_unique_id_and_persists_ticket(self):
        first_response = self.create_ticket()
        second_response = self.create_ticket()

        self.assertEqual(first_response.status_code, 201)
        self.assertEqual(second_response.status_code, 201)
        first_ticket = first_response.get_json()["ticket"]
        second_ticket = second_response.get_json()["ticket"]
        self.assertTrue(first_ticket["ticket_id"].startswith("TKT-"))
        self.assertNotEqual(first_ticket["ticket_id"], second_ticket["ticket_id"])
        self.assertEqual(first_ticket["status"], "Submitted")

        listing = self.client.get("/api/tickets").get_json()["tickets"]
        self.assertEqual(len(listing), 2)
        tickets_by_id = {ticket["ticket_id"]: ticket for ticket in listing}
        for field, value in SAMPLE_TICKET.items():
            self.assertEqual(tickets_by_id[first_ticket["ticket_id"]][field], value)
        self.assertEqual(
            tickets_by_id[first_ticket["ticket_id"]]["status"],
            "Submitted",
        )

    def test_required_fields_are_validated(self):
        response = self.client.post(
            "/api/tickets",
            json={**SAMPLE_TICKET, "description": "  "},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("description", response.get_json()["fields"])
        self.assertEqual(self.client.get("/api/tickets").get_json()["tickets"], [])

    def test_ticket_creation_rejects_non_json_malformed_and_missing_fields(self):
        non_json = self.client.post(
            "/api/tickets",
            data=json.dumps(SAMPLE_TICKET),
            content_type="text/plain",
        )
        self.assertEqual(non_json.status_code, 400)

        malformed = self.client.post(
            "/api/tickets",
            data="{",
            content_type="application/json",
        )
        self.assertEqual(malformed.status_code, 400)
        self.assertIn("valid JSON", malformed.get_json()["error"])

        missing_fields = self.client.post("/api/tickets", json={})
        self.assertEqual(missing_fields.status_code, 400)
        self.assertEqual(
            set(missing_fields.get_json()["fields"]),
            {"subject", "description", "issue_category", "impact", "urgency"},
        )
        self.assertEqual(self.client.get("/api/tickets").get_json()["tickets"], [])

    def test_support_agent_can_update_ticket_status(self):
        created = self.create_ticket().get_json()["ticket"]

        for status in ("In Progress", "Resolved", "Submitted"):
            with self.subTest(status=status):
                response = self.client.patch(
                    f"/api/tickets/{created['ticket_id']}/status",
                    json={"status": status},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.get_json()["ticket"]["status"], status)

    def test_invalid_status_is_rejected_without_changing_ticket(self):
        created = self.create_ticket().get_json()["ticket"]

        for payload in ({}, {"status": "Closed"}):
            with self.subTest(payload=payload):
                response = self.client.patch(
                    f"/api/tickets/{created['ticket_id']}/status",
                    json=payload,
                )
                self.assertEqual(response.status_code, 400)

        current = self.client.get("/api/tickets").get_json()["tickets"][0]
        self.assertEqual(current["status"], "Submitted")

    def test_agent_queue_includes_ai_suggestions_without_changing_ticket(self):
        response = self.client.post(
            "/api/tickets",
            json={
                **SAMPLE_TICKET,
                "issue_category": "other",
                "description": "The approved work application closes while opening.",
            },
        )
        created = response.get_json()["ticket"]
        stored_fields = (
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
        before = {field: created[field] for field in stored_fields}

        response = self.client.get("/api/tickets")

        self.assertEqual(response.status_code, 200)
        ticket = response.get_json()["tickets"][0]
        self.assertEqual(
            {field: ticket[field] for field in stored_fields},
            before,
        )
        self.assertEqual(ticket["ai_suggestions"]["category"]["category"], "software")
        self.assertIn("category", ticket["ai_suggestions"])
        self.assertIn("knowledge_articles", ticket["ai_suggestions"])

    def test_ai_assistance_returns_not_found_for_unknown_ticket(self):
        response = self.client.post(
            "/api/tickets/TKT-SYNTHETIC-MISSING/ai-assistance"
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error"], "Ticket not found.")

    def test_existing_database_is_migrated_without_losing_tickets(self):
        database_path = Path(self.temporary_directory.name) / "legacy.sqlite3"
        connection = sqlite3.connect(database_path)
        try:
            connection.execute(
                """
                CREATE TABLE tickets (
                    ticket_id TEXT PRIMARY KEY,
                    subject TEXT NOT NULL,
                    issue_category TEXT NOT NULL,
                    description TEXT NOT NULL,
                    impact TEXT NOT NULL,
                    urgency TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'Submitted',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                INSERT INTO tickets VALUES (
                    'TKT-LEGACY', 'Synthetic legacy ticket', 'hardware',
                    'Legacy synthetic ticket description.', 'One user',
                    'Some work affected', 'Submitted', '2026-01-01', '2026-01-01'
                )
                """
            )
            connection.commit()
        finally:
            connection.close()

        migrated_app = create_app(
            {
                "TESTING": True,
                "DATABASE": str(database_path),
            }
        )
        ticket = migrated_app.test_client().get("/api/tickets").get_json()["tickets"][0]

        self.assertEqual(ticket["ticket_id"], "TKT-LEGACY")
        self.assertEqual(ticket["conversation"], "")


if __name__ == "__main__":
    unittest.main()
