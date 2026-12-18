# Synthetic Ticket Dataset Quality Report

**Report basis:** Automated checks run against the generated CSV and knowledge-base JSON
**Dataset status:** Synthetic capstone data; not independently human-reviewed
**Verification mode:** Fixed-seed, byte-for-byte regeneration check passed

## 1. Files and Scope Checked

- `data/synthetic_tickets/synthetic_tickets.csv`
- `data/knowledge_base/knowledge_base.json`

The CSV contains 18 fields: the 13 fields proposed in AI Solution Design 01 plus five Activity 02 scenario and uncertainty fields (`scenario_symptom`, `scenario_variant`, `clarification_required`, `missing_information`, and `priority_evidence`). The JSON contains 25 synthetic support articles. No model was trained or evaluated for this report.

## 2. Record and Label Distributions

### Total records

**500 synthetic ticket records**

### Category distribution

| Category | Count |
|---|---:|
| `hardware` | 100 |
| `software` | 100 |
| `network` | 100 |
| `access` | 100 |
| `other` | 100 |
| **Total** | **500** |

### Priority distribution

| Priority state | Count |
|---|---:|
| P1 - Critical | 8 |
| P2 - High | 142 |
| P3 - Normal | 150 |
| P4 - Low | 150 |
| Unassigned pending clarification | 50 |
| **Total** | **500** |

The 50 unassigned priorities occur only in records marked `clarification_required=true`; impact and urgency are `Not stated` for these records. The four priority definitions and all assigned labels are proposed synthetic capstone labels, not an organization's approved policy or real-world demand distribution.

## 3. Automated Validation Results

The standard-library generator validated the staged files before writing, then validated the written files. A separate `--verify-only` run validated the current files and compared them byte-for-byte with content regenerated in memory from the fixed seed.

| Check | Actual result |
|---|---|
| CSV header and field order | Pass; 18 fields |
| Ticket records | 500; pass |
| Category values and exactly 100 records per category | 0 invalid; pass |
| Priority values and designed distribution | 0 invalid; pass |
| Clarification-required records | 50; all have blank priority and stated unknown impact/urgency |
| Clarification flag values and priority-state consistency | 0 invalid or mismatched; pass |
| Missing values in fields other than intentionally blank priority | 0 |
| Duplicate ticket IDs | 0; 500 unique |
| Duplicate normalized descriptions | 0; 500 unique |
| Duplicate complete records | 0 |
| Category-to-team mismatches | 0 |
| Impact/urgency/priority profile mismatches | 0 |
| Scenario-family/category/symptom mismatches | 0 |
| Unsupported priority-evidence values | 0 |
| Knowledge articles | 25; unique IDs and required fields present |
| Article IDs referenced | 25 of 25; none unreferenced |
| Invalid or cross-category article references | 0 |
| Scenario-to-article mapping mismatches | 0 against the curated generator mapping |
| Scenario split groups | 50 groups with 10 records each; no missing groups |
| Sensitive-content flags | `false`: 500; `true`: 0 |
| Email-, IPv4-, phone-, and credential-assignment pattern scan | No matches |
| Fixed-seed byte-for-byte verification | Pass |

All descriptions and ticket IDs are unique. Text diversity counts from the generated CSV: 455 unique conversations, 500 unique summaries, and 355 unique response drafts. Some repetition is intentional in the synthetic clarifying prompts and response templates.

The article-relevance validation checks every ticket against its curated scenario-family/article mapping and category; it is a deterministic consistency check, not an independent human semantic judgment. The sensitive-pattern scan checks selected formats and is not proof that every possible sensitive value has been detected.

## 4. Human Review Status

All counts above are automated validation results. No independent human review of scenario realism, labels, summaries, responses, article usefulness, or article safety is claimed. Human review and adjudication should follow `02_Labeling_Guidelines.md` before using the data to evaluate AI behavior.

## 5. Limitations and Quality Concerns

- **Smaller than the AI01 planning recommendation:** AI Solution Design 01 suggests approximately 2,000-5,000 records as an initial planning range. This activity intentionally contains 500 records and is a smaller prototype dataset.
- **Synthetic and engineered distribution:** Categories are exactly balanced at 100 each. Priority counts and the 50 clarification cases are deliberately set by the generator; neither estimates real employee support demand.
- **Limited P1 support:** Only eight records receive P1. This is a small synthetic class and is not adequate evidence of real-world P1 behavior or performance.
- **Template-family correlation:** Records share scenario families and some response phrasing. Keep each `split_group` wholly within one later train/validation/test partition to reduce leakage. Related variants are not independent evidence.
- **Semantic checks are curated rules:** The generator verifies service-specific symptoms and expected article IDs from a hand-authored mapping. Automated consistency does not establish that each article is the best possible answer or that a human would agree with the scenario.
- **No independent review or model evaluation:** Structural checks do not establish label correctness, model accuracy, production suitability, or business benefit.
- **Pattern scanning is limited:** Selected automated checks do not guarantee that all sensitive content has been detected. Continue using synthetic data only.

## 6. Conclusion

The generated files pass the documented automated checks for record count, category and priority distributions, uniqueness, category/team alignment, impact/urgency/priority consistency, clarification handling, scenario-to-symptom mapping, article references, split groups, sensitive-pattern scanning, and fixed-seed reproducibility. All 25 knowledge articles are referenced by at least one ticket. These results describe only this synthetic dataset and do not demonstrate model performance or production outcomes.
