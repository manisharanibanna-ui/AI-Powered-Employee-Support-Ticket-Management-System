# Synthetic Ticket Labeling Guidelines

**Status:** Proposed guidelines for this capstone dataset
**Policy note:** These labels are not an organization's approved support or priority policy.

## 1. Purpose and Scope

Use these guidelines to create and review synthetic employee IT support tickets for the AI/ML capstone. They define consistent labels for five categories, impact, urgency, proposed priority, illustrative assigned teams, knowledge references, and the supplemental scenario/uncertainty fields in Activity 02.

The dataset contains synthetic scenarios only. Do not copy real tickets or include real employee names, email addresses, phone numbers, IP addresses, credentials, authentication codes, or confidential company information. These guidelines support repeatable dataset preparation and QA; they do not establish production performance.

The first 13 CSV fields follow AI Solution Design 01. Activity 02 adds five dataset-quality fields: `scenario_symptom`, `scenario_variant`, `clarification_required`, `missing_information`, and `priority_evidence`. These additions document the synthetic scenario family and make uncertainty and label evidence auditable; they do not represent new model outputs or an approved workflow policy.

## 2. Category Definitions and Examples

Choose the best-supported category from the controlled set. Categorize the issue described, not the strength of the wording or a suspected cause.

| Category | Definition | Synthetic example |
|---|---|---|
| `hardware` | A physical computer, accessory, or peripheral is unavailable or behaving unexpectedly. | “The external display remains blank while the laptop screen works.” |
| `software` | An approved application or software feature fails or behaves unexpectedly, without the primary issue being connectivity or authorization. | “The document editor does not save a change as expected.” |
| `network` | A wired, wireless, remote, or other network connection is unavailable, slow, or intermittent. | “The approved Wi-Fi connection disconnects during ordinary work.” |
| `access` | Sign-in, authorization, account availability, or access to a work resource is the main issue. | “The normal sign-in flow returns to the sign-in page.” |
| `other` | A general IT question or an unclear issue that cannot reasonably be assigned to the other four categories from the available description. | “The affected work tool and unexpected behavior are not yet clear.” |

Use `other` for genuine uncertainty or general support questions, not as a substitute for reading the description. If the record supports a specific category, use that category. Keep scenario symptoms specific to their device, application, or service family.

## 3. Impact and Urgency Interpretation

- **Impact** describes the scope and consequence stated in the description or conversation: one user, a limited group, or many users. Do not infer the affected-user count from words such as “urgent.”
- **Urgency** describes how soon support is needed based on work interruption, time sensitivity, and any workable alternative. Distinguish blocked work with no reasonable workaround from an inconvenience that allows work to continue.
- Use only evidence stated in the record. Do not add a critical-service designation, number of users, blocked task, or workaround that the scenario does not support.
- Check that the selected impact and urgency agree with the service family and each other. A personal device scenario should not claim a group is affected unless the ticket explicitly establishes a shared service or group impact.
- The generated set pairs user scope/workaround details in the conversation with the symptom in the description. Review both before accepting a label.

## 4. Proposed Priority Definitions

These are the proposed synthetic-label definitions from AI Solution Design 01. They are for this capstone dataset only and are not an organization's approved support policy.

- **P1 - Critical:** Severe disruption to a critical service or many users; no reasonable workaround.
- **P2 - High:** Significant work impact or a time-sensitive issue; a limited workaround may exist.
- **P3 - Normal:** Individual or limited impact with a workable alternative or non-immediate need.
- **P4 - Low:** Low-impact question or request that does not block work.

Assign priority only when the scenario provides enough evidence for impact and urgency. Strong wording alone does not justify a high priority. Do not assign P1 by default or infer that a service is critical.

For records that lack a symptom, impact, or workaround detail needed to justify a priority:

- Set `clarification_required` to `true`.
- Set `priority` to an empty value. Do not use P4 as a substitute for unknown.
- Use `Not stated` for `impact` and `urgency` when those details have not been established.
- List the missing facts in `missing_information`; ask a relevant question in the response/conversation rather than guessing.
- Use `scenario_variant=clarification` and `scenario_symptom=unspecified`.

The current 500-record synthetic dataset has 450 priority-labeled examples and 50 explicit clarification cases with unassigned priorities. This is a deliberate capstone data design, not an organizational policy or demand estimate.

## 5. Assigned-Team Labeling Rules

The dataset uses an illustrative category-to-team mapping:

| Category | Synthetic assigned team |
|---|---|
| `hardware` | Endpoint Support |
| `software` | Application Support |
| `network` | Network Support |
| `access` | Access Support |
| `other` | Service Desk |

These team names and mappings are examples, not verified organizational teams or routing rules. Assign based on the primary category. Use the Service Desk for genuinely unclear/general IT requests requiring triage.

## 6. Scenario and Ambiguity Labels

- `split_group` identifies one of 50 scenario families. Keep all records with the same value together in any later train/validation/test split.
- `scenario_symptom` must match the service-specific symptom in that family's curated scenario definition. The 50 families each contain nine supported-priority variants and one clarification variant.
- `scenario_variant` is `0` through `8` for supported-priority examples and `clarification` for an insufficient-information example.
- `clarification_required` is `true` only when key details are deliberately absent. Such records must not receive a guessed priority.
- `missing_information` is a JSON array of details to collect. It must not claim those details are known.
- `priority_evidence` briefly explains the evidence represented in the impact/urgency fields. It is not a calibrated model explanation or proof of policy compliance.
- Preserve uncertainty: do not invent a device, application, user count, cause, business impact, or attempted fix. Ask for clarification or abstain when evidence is insufficient.

The dataset uses clear, deliberately constructed examples. Automated checks verify consistency with the generator's curated scenario map; that check does not replace human review of realism or meaning.

## 7. Sensitive-Content Flags

- Set `sensitive_content_flag` to `false` for synthetic records that contain no sensitive or secret-like content.
- Set it to `true` if review or screening identifies personal information, credentials, authentication codes, private addresses, or confidential material. Do not preserve an actual secret in order to label it.
- Remove and safely replace problematic content with a neutral synthetic description before retaining a record. Record the flag/review outcome without reproducing the value.
- A `false` flag or clean automated pattern scan is not proof that every possible sensitive value has been detected. Use synthetic content only.

## 8. Summary, Response, and Knowledge References

- **`summary_reference`:** Concisely restate the reported issue and explicitly stated impact/urgency. Do not add a diagnosis, completed fix, or unsupported business consequence.
- **`response_reference`:** Draft a clear, respectful, non-committal response grounded in a relevant article or ask for missing details. Do not promise resolution time, claim an action occurred, or instruct unsafe work.
- **`knowledge_article_ids`:** Use a JSON array of IDs present in `data/knowledge_base/knowledge_base.json`. Select by the actual service and symptom, not category alone. An empty array is allowed when no article is suitable.
- **`conversation`:** Use a JSON array of synthetic dialogue turns. Keep employee-stated facts distinct from questions and ensure scope/workaround details do not contradict the described scenario.

## 9. Duplicate Detection and Label Consistency

- Require unique `ticket_id` values and compare normalized descriptions (trim whitespace and case-fold) for exact duplicates.
- Review near-duplicates by `split_group`; do not treat paraphrases from one family as independent evaluation evidence.
- Check category/team alignment, scenario-to-symptom consistency, impact/urgency/priority evidence, clarification-state rules, valid and relevant article IDs, and field completeness.
- Keep category and priority counts intentional and report the resulting distributions. The dataset is balanced at 100 records per category. Priority counts are engineered; neither distribution estimates real support demand.
- The generator uses a fixed random seed and includes verification-only mode for structural, semantic-map, and byte-for-byte reproducibility checks.

## 10. Reviewer Disagreement Resolution

1. Reviewers independently compare the description and conversation with these definitions and record evidence for the proposed label.
2. Identify whether disagreement is caused by missing information, an unclear definition, or inconsistent application of a rule.
3. If evidence does not resolve it, refer the record to a designated adjudicator or project reviewer. Do not choose the more severe label by default.
4. Record the adjudicated label and rationale, update this guide if a rule was unclear, and recheck other records affected by the interpretation.
5. Keep review status separate from model results. Do not describe the dataset as independently human-reviewed unless that review has actually been completed and documented.
