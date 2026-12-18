# Baseline Ticket Classifier and Retrieval Evaluation

**Status:** Initial automated capstone evaluation
**Data:** Existing synthetic Activity 02 CSV and knowledge-base JSON
**Human review:** Not independently human-reviewed
**Production interpretation:** These results do not demonstrate real-world performance.

## 1. Baseline implementation

- **Classifier:** scikit-learn 1.10.0 `TfidfVectorizer` with unigrams/bigrams and `LogisticRegression` (maximum 1,000 iterations).
- **Input feature:** Ticket `description` only. The stored category, impact, priority, summary, conversation, and article references are not classifier features.
- **Target:** `issue_category` (`hardware`, `software`, `network`, `access`, or `other`).
- **Knowledge retrieval:** TF-IDF cosine similarity over each existing article's title, category, issue description, and troubleshooting steps. The dashboard displays up to three articles scoring at least 0.08. Similarity is a ranking signal, not a probability.
- **Uncertainty handling:** Empty/non-text classifier inputs are rejected. The classifier abstains and requests clarification when its top probability is below 0.35, its margin over the next class is below 0.05, or no known terms are present. The displayed probability is not calibrated.

The application trains the classifier in memory at startup using the training partition described below. Category and article results are labeled as AI suggestions for agent review; they do not update ticket fields, workflow status, access, or security settings.

## 2. Split and evaluation method

The split is deterministic (seed `20261218`) and stratified by category at the scenario-family level. Two complete `split_group` families from each category were held out:

| Partition | Tickets | Scenario groups |
|---|---:|---:|
| Training | 400 | 40 |
| Held-out evaluation | 100 | 10 |

The train and evaluation group intersection was **0**. Each held-out category had 20 tickets. No related scenario-family records were split between training and evaluation. Metrics were computed on the held-out records, not on training predictions.

## 3. Actual classification results

| Category | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Hardware | 1.000 | 0.950 | 0.974 | 20 |
| Software | 1.000 | 1.000 | 1.000 | 20 |
| Network | 1.000 | 1.000 | 1.000 | 20 |
| Access | 0.952 | 1.000 | 0.976 | 20 |
| Other | 1.000 | 1.000 | 1.000 | 20 |
| **Overall accuracy** |  |  | **0.990** | **100** |
| **Macro-average F1** |  |  | **0.990** | **100** |

The confusion matrix had one error: one held-out hardware ticket was predicted as access. The remaining 99 tickets were classified correctly.

For comparison, a majority-class baseline on this balanced held-out set achieved **0.200 accuracy** and **0.067 macro-F1**. The baseline uses the most frequent training label; because the training categories are tied, its accuracy is the expected one-in-five result on this balanced test.

## 4. Retrieval and input checks

Automated tests verified that:

- A synthetic external-display query retrieves the existing `KB-HW-002` article as the top match.
- Blank and unknown-term retrieval queries return no article suggestions.
- Blank, whitespace-only, and non-text classifier inputs are rejected.
- A generic “I need help” classifier query abstains and requests clarification.
- An agent queue response includes category and article suggestions while leaving the stored ticket category and status unchanged.

These are focused functional tests, not a full human relevance assessment of every ticket/article pair.

## 5. Reproduction

From the project root, run:

```powershell
python scripts/evaluate_ticket_classifier.py
```

The command reloads the existing CSV, reconstructs the fixed group split, trains the baseline, and prints accuracy, per-class precision/recall/F1/support, majority-baseline metrics, and the confusion matrix. Tests run with:

```powershell
python -m unittest discover -s tests -v
```

## 6. Limitations

- The dataset is small, synthetic, balanced, and generated from a finite set of scenario families. Strong results on this controlled holdout may reflect lexical/template regularities and do not estimate performance on real employee language.
- The evaluation contains only 20 records per class and two held-out families per class; scores can change substantially with a different family split.
- The dataset and labeling have not been independently human-reviewed. Automated metrics do not establish label correctness, article quality, fairness, or operational benefit.
- Confidence values are not probability-calibrated. The abstention thresholds are initial safeguards, not validated acceptance criteria.
- Retrieval has only focused automated relevance tests; it has not been evaluated with a human-labeled relevance set or precision-at-k study.
- The model is retrained at app startup. Persistent model artifact/version management, monitoring, authentication/authorization, and production deployment controls remain out of scope.

Treat all results as an initial synthetic capstone baseline only.
