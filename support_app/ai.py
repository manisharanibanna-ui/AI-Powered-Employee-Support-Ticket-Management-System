"""Baseline ticket classification and knowledge article retrieval."""

import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.metrics.pairwise import linear_kernel
from sklearn.pipeline import Pipeline


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATASET_PATH = ROOT / "data" / "synthetic_tickets" / "synthetic_tickets.csv"
DEFAULT_KNOWLEDGE_BASE_PATH = ROOT / "data" / "knowledge_base" / "knowledge_base.json"
CATEGORIES = ("hardware", "software", "network", "access", "other")
TRAINING_SEED = 20261218
TEST_GROUPS_PER_CATEGORY = 2
MIN_CATEGORY_CONFIDENCE = 0.35
MIN_CATEGORY_MARGIN = 0.05
MIN_ARTICLE_RELEVANCE = 0.08
MAX_INPUT_LENGTH = 8000


def load_ticket_records(dataset_path=DEFAULT_DATASET_PATH):
    with Path(dataset_path).open("r", encoding="utf-8", newline="") as source:
        rows = list(csv.DictReader(source))

    required_fields = {"description", "issue_category", "split_group"}
    if not rows or not required_fields.issubset(rows[0]):
        raise ValueError("Training CSV is empty or missing required classifier fields.")
    for row in rows:
        if row["issue_category"] not in CATEGORIES:
            raise ValueError("Training CSV contains an unknown issue category.")
        if not row["description"].strip() or not row["split_group"].strip():
            raise ValueError("Training CSV contains a blank description or split_group.")
    return rows


def split_by_scenario_group(
    rows,
    test_groups_per_category=TEST_GROUPS_PER_CATEGORY,
    seed=TRAINING_SEED,
):
    if not isinstance(test_groups_per_category, int) or test_groups_per_category < 1:
        raise ValueError("test_groups_per_category must be a positive integer.")

    groups_by_category = defaultdict(set)
    category_by_group = {}
    for row in rows:
        category = row["issue_category"]
        group = row["split_group"]
        previous_category = category_by_group.setdefault(group, category)
        if previous_category != category:
            raise ValueError("A scenario split group contains multiple categories.")
        groups_by_category[category].add(group)

    if set(groups_by_category) != set(CATEGORIES):
        raise ValueError("Training CSV must contain all five ticket categories.")

    randomizer = random.Random(seed)
    test_groups = set()
    for category in CATEGORIES:
        available_groups = sorted(groups_by_category[category])
        if len(available_groups) <= test_groups_per_category:
            raise ValueError(
                f"Category {category!r} needs more scenario groups for a group split."
            )
        test_groups.update(
            randomizer.sample(available_groups, test_groups_per_category)
        )

    train_rows = [row for row in rows if row["split_group"] not in test_groups]
    test_rows = [row for row in rows if row["split_group"] in test_groups]
    train_groups = {row["split_group"] for row in train_rows}
    actual_test_groups = {row["split_group"] for row in test_rows}
    if train_groups.intersection(actual_test_groups):
        raise ValueError("Scenario-family leakage detected between train and test.")
    return train_rows, test_rows, train_groups, actual_test_groups


def train_category_model(dataset_path=DEFAULT_DATASET_PATH, seed=TRAINING_SEED):
    rows = load_ticket_records(dataset_path)
    train_rows, test_rows, train_groups, test_groups = split_by_scenario_group(
        rows, seed=seed
    )
    model = Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    strip_accents="unicode",
                    sublinear_tf=True,
                ),
            ),
            (
                "classifier",
                LogisticRegression(max_iter=1000, random_state=seed),
            ),
        ]
    )
    train_text = [row["description"] for row in train_rows]
    train_labels = [row["issue_category"] for row in train_rows]
    test_text = [row["description"] for row in test_rows]
    test_labels = [row["issue_category"] for row in test_rows]
    model.fit(train_text, train_labels)
    predictions = model.predict(test_text)
    report = classification_report(
        test_labels,
        predictions,
        labels=list(CATEGORIES),
        output_dict=True,
        zero_division=0,
    )
    majority_label = sorted(
        Counter(train_labels).items(),
        key=lambda item: (-item[1], item[0]),
    )[0][0]
    majority_predictions = [majority_label] * len(test_labels)
    majority_report = classification_report(
        test_labels,
        majority_predictions,
        labels=list(CATEGORIES),
        output_dict=True,
        zero_division=0,
    )
    metrics = {
        "model": "TF-IDF (unigrams and bigrams) with Logistic Regression",
        "scikit_learn_version": sklearn.__version__,
        "seed": seed,
        "train_ticket_count": len(train_rows),
        "test_ticket_count": len(test_rows),
        "train_scenario_group_count": len(train_groups),
        "test_scenario_group_count": len(test_groups),
        "scenario_group_overlap_count": len(train_groups.intersection(test_groups)),
        "accuracy": accuracy_score(test_labels, predictions),
        "macro_f1": report["macro avg"]["f1-score"],
        "majority_baseline_accuracy": accuracy_score(
            test_labels, majority_predictions
        ),
        "majority_baseline_macro_f1": majority_report["macro avg"]["f1-score"],
        "confusion_matrix_labels": list(CATEGORIES),
        "confusion_matrix": confusion_matrix(
            test_labels,
            predictions,
            labels=list(CATEGORIES),
        ).tolist(),
        "per_class": {
            category: {
                "precision": report[category]["precision"],
                "recall": report[category]["recall"],
                "f1": report[category]["f1-score"],
                "support": int(report[category]["support"]),
            }
            for category in CATEGORIES
        },
    }
    return model, metrics


class TicketCategoryClassifier:
    def __init__(
        self,
        model,
        confidence_threshold=MIN_CATEGORY_CONFIDENCE,
        margin_threshold=MIN_CATEGORY_MARGIN,
    ):
        self.model = model
        self.confidence_threshold = confidence_threshold
        self.margin_threshold = margin_threshold

    def suggest(self, description):
        if not isinstance(description, str) or not description.strip():
            raise ValueError("Provide a non-empty ticket description.")
        description = description.strip()
        if len(description) > MAX_INPUT_LENGTH:
            raise ValueError(
                f"Ticket description must be {MAX_INPUT_LENGTH} characters or fewer."
            )

        vectorizer = self.model.named_steps["tfidf"]
        vector = vectorizer.transform([description])
        if vector.nnz == 0:
            return self._abstention(0.0, "No recognizable ticket terms were found.")

        probabilities = self.model.predict_proba([description])[0]
        ranked = sorted(
            zip(probabilities, self.model.classes_),
            key=lambda item: item[0],
            reverse=True,
        )
        confidence, category = ranked[0]
        margin = confidence - ranked[1][0]
        if (
            confidence < self.confidence_threshold
            or margin < self.margin_threshold
        ):
            return self._abstention(
                confidence,
                "The description does not support a clear category; ask for clarification.",
            )
        return {
            "category": category,
            "confidence": round(float(confidence), 4),
            "requires_clarification": False,
            "reason": "Suggested from the ticket description; agent review is required.",
        }

    @staticmethod
    def _abstention(confidence, reason):
        return {
            "category": None,
            "confidence": round(float(confidence), 4),
            "requires_clarification": True,
            "reason": reason,
        }


class KnowledgeBaseRetriever:
    def __init__(self, knowledge_base_path=DEFAULT_KNOWLEDGE_BASE_PATH):
        with Path(knowledge_base_path).open("r", encoding="utf-8") as source:
            knowledge_base = json.load(source)
        articles = knowledge_base.get("articles") if isinstance(knowledge_base, dict) else None
        if not isinstance(articles, list) or not articles:
            raise ValueError("Knowledge base JSON must contain a non-empty articles list.")

        article_ids = set()
        self.articles = []
        article_texts = []
        for article in articles:
            required = ("article_id", "title", "category", "issue_description")
            if not isinstance(article, dict) or any(
                not isinstance(article.get(field), str) or not article[field].strip()
                for field in required
            ):
                raise ValueError("Knowledge base contains an article with invalid fields.")
            if article["article_id"] in article_ids:
                raise ValueError("Knowledge base contains duplicate article IDs.")
            article_ids.add(article["article_id"])
            self.articles.append(article)
            article_texts.append(
                " ".join(
                    [
                        article["title"],
                        article["category"],
                        article["issue_description"],
                        " ".join(article.get("troubleshooting_steps", [])),
                    ]
                )
            )

        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            ngram_range=(1, 2),
            strip_accents="unicode",
            stop_words="english",
        )
        self.article_matrix = self.vectorizer.fit_transform(article_texts)

    def retrieve(self, query, top_k=3):
        if not isinstance(query, str):
            raise ValueError("Knowledge search query must be text.")
        if len(query) > MAX_INPUT_LENGTH:
            raise ValueError(f"Knowledge search query must be {MAX_INPUT_LENGTH} characters or fewer.")
        if not isinstance(top_k, int) or isinstance(top_k, bool) or top_k < 1:
            raise ValueError("top_k must be a positive integer.")
        if not query.strip():
            return []

        query_vector = self.vectorizer.transform([query.strip()])
        if query_vector.nnz == 0:
            return []
        scores = linear_kernel(query_vector, self.article_matrix).ravel()
        ranked_indexes = sorted(
            range(len(self.articles)),
            key=lambda index: scores[index],
            reverse=True,
        )
        results = []
        for index in ranked_indexes:
            score = float(scores[index])
            if score < MIN_ARTICLE_RELEVANCE:
                continue
            article = self.articles[index]
            results.append(
                {
                    "article_id": article["article_id"],
                    "title": article["title"],
                    "category": article["category"],
                    "issue_description": article["issue_description"],
                    "troubleshooting_steps": article.get("troubleshooting_steps", []),
                    "contact_support_when": article.get("contact_support_when", ""),
                    "limitations_or_warnings": article.get("limitations_or_warnings", ""),
                    "relevance_score": round(score, 4),
                }
            )
            if len(results) >= top_k:
                break
        return results


def build_ai_services(dataset_path=DEFAULT_DATASET_PATH, knowledge_base_path=DEFAULT_KNOWLEDGE_BASE_PATH):
    model, metrics = train_category_model(dataset_path)
    return {
        "classifier": TicketCategoryClassifier(model),
        "knowledge_retriever": KnowledgeBaseRetriever(knowledge_base_path),
        "evaluation": metrics,
    }
