"""Tests for the baseline classifier and knowledge retrieval."""

import unittest

from support_app.ai import (
    KnowledgeBaseRetriever,
    TicketCategoryClassifier,
    train_category_model,
)


class TicketAiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model, cls.metrics = train_category_model()
        cls.classifier = TicketCategoryClassifier(model)
        cls.retriever = KnowledgeBaseRetriever()

    def test_classifier_predicts_a_supported_category(self):
        suggestion = self.classifier.suggest(
            "The external display remains blank while the laptop screen works."
        )

        self.assertEqual(suggestion["category"], "hardware")
        self.assertFalse(suggestion["requires_clarification"])
        self.assertGreaterEqual(suggestion["confidence"], 0.35)

    def test_classifier_rejects_empty_or_invalid_input(self):
        for invalid in ("", "   ", None, 123):
            with self.subTest(value=invalid):
                with self.assertRaises(ValueError):
                    self.classifier.suggest(invalid)

    def test_unclear_classifier_input_abstains(self):
        suggestion = self.classifier.suggest("I need help")

        self.assertIsNone(suggestion["category"])
        self.assertTrue(suggestion["requires_clarification"])

    def test_knowledge_retrieval_returns_relevant_existing_article(self):
        suggestions = self.retriever.retrieve(
            "The external display stays blank when connected to my laptop."
        )

        self.assertTrue(suggestions)
        self.assertEqual(suggestions[0]["article_id"], "KB-HW-002")
        self.assertGreaterEqual(suggestions[0]["relevance_score"], 0.08)
        self.assertTrue(suggestions[0]["troubleshooting_steps"])
        self.assertTrue(suggestions[0]["limitations_or_warnings"])

    def test_knowledge_retrieval_handles_unclear_and_invalid_queries(self):
        self.assertEqual(self.retriever.retrieve(""), [])
        self.assertEqual(self.retriever.retrieve("xyzquux"), [])
        with self.assertRaises(ValueError):
            self.retriever.retrieve(None)

    def test_evaluation_split_keeps_scenario_groups_separate(self):
        self.assertEqual(self.metrics["train_ticket_count"], 400)
        self.assertEqual(self.metrics["test_ticket_count"], 100)
        self.assertEqual(self.metrics["scenario_group_overlap_count"], 0)
        self.assertEqual(self.metrics["test_scenario_group_count"], 10)


if __name__ == "__main__":
    unittest.main()
