# KPI and Value Measurement

**Status:** Measurement framework for the implemented prototype and proposed future organizational evaluation.

This document separates verified technical evidence from proposed business outcomes. It does not claim that the prototype has produced real-world time savings, cost savings, service improvements, or employee value. Organizational baselines and targets are not available.

## 1. Project value proposition

### Potential employee value

- Provides a consistent employee-facing way to describe an IT issue.
- Asks follow-up questions when essential details are missing.
- Presents a ticket draft for employee review before submission.
- Shows relevant existing knowledge-base content and clearly identifies unsupported guidance.

Whether these capabilities reduce submission time or improve employee experience is not yet measured.

### Potential support-agent value

- Presents submitted tickets in a queue.
- Supplies category suggestions, knowledge-article suggestions, summaries, and editable response drafts for review.
- Retains manual status control and allows agents to approve a draft only for manual use.

Whether these capabilities reduce handling effort or improve resolution quality is not yet measured.

## 2. KPI table

### Technical/model metrics

| KPI name | Definition | Measurement method | Data source | Measurement frequency | Baseline | Proposed target |
|---|---|---|---|---|---|---|
| Ticket category accuracy | Percentage of held-out synthetic descriptions assigned the correct category. | Run the fixed 400/100 scenario-group split and compare predictions with existing synthetic labels. | `data/synthetic_tickets/synthetic_tickets.csv` and `scripts/evaluate_ticket_classifier.py` | Before and after a classifier change; synthetic holdout only | **Measured:** 99.0% overall accuracy on the 100-ticket held-out synthetic set. | **Proposed:** 95.0% or higher with human review and unchanged evidence set; target is not achieved as a real-world commitment. |
| Per-class precision, recall, and F1 | Category-specific classification quality on the held-out synthetic set. | Generate precision, recall, F1, support, and confusion-matrix metrics for each category. | Synthetic CSV and evaluation script | Before and after classifier changes | **Measured:** Hardware 0.974 F1, Software 1.000, Network 1.000, Access 0.976, Other 1.000; macro-F1 0.990 on the held-out synthetic set. | **Proposed:** Per-class F1 targets require stakeholder validation; no organizational target is claimed. |
| Knowledge retrieval relevance | Degree to which retrieved articles match the relevant synthetic issue and scenario. | Use focused article/category assertions and an independently labeled relevance set with precision-at-k and human judgments. | Existing synthetic KB tests and a future human-labeled relevance set | At retrieval changes and before release | **Not Measured:** no independent human relevance set exists. Focused automated checks include a synthetic external-display query retrieving `KB-HW-002`. | **Proposed:** Define and agree an article relevance measure and target after human labeling. |
| AI fallback frequency | Percentage of requested assistant/summary/draft generations that use local fallback instead of accepted live LLM output. | Count provider, validation, and unsafe-context fallback outcomes per live or production request and divide by AI generation attempts. | Future application telemetry or event logs; current result files contain live incident records | Weekly in a pilot; current prototype has no production telemetry | **Not Measured:** no aggregate organizational or sustained live-provider baseline exists. | **Proposed:** Set an alert threshold after a baseline period; target remains TBD. |
| LLM live feature verification | Percentage of controlled live feature checks that receive accepted live LLM text. | Record provider response, feature name, validation result, and latency for a fixed synthetic test set. | Mocked tests and controlled live provider checks | Before release and after provider/model changes | **Measured historically:** one employee assistant result and one ticket-summary result accepted live output; the controlled agent response-draft result timed out. The live evidence is limited and not a reliability baseline. | **Proposed:** Define minimum repeated live checks and availability criteria; none have been achieved as an organizational target. |
| Human approval compliance | Percentage of response drafts for which an agent approval action was completed before copy/use. | Count approved/current drafts and copy actions with an application audit event; compare against draft copy or use events. | Future agent-action audit events; current JavaScript tests verify controls | Daily or weekly in a pilot | **Not Measured:** no production or pilot usage data exists. Existing tests verify that copying requires approval. | **Proposed:** 100% approval compliance for all manual response copies; target is proposed, not achieved. |

### Business outcome metrics

| KPI name | Definition | Measurement method | Data source | Measurement frequency | Baseline | Proposed target |
|---|---|---|---|---|---|---|
| Ticket creation success rate | Percentage of started or valid ticket submissions that are successfully created. | Separate assistant confirmations and direct form submissions; count successful creation by confirmation/form attempt and calculate success percentages. | Future application event and submission logs | Daily or weekly | **Not Measured:** no production baseline exists. | **Proposed:** Agree an organization-specific target after baseline measurement. |
| Time required to submit a ticket | Median elapsed time from employee opening the submission assistant/form to confirmed creation. | Timestamp session start and successful confirmation/direct submission; report median and distribution with synthetic test runs excluded. | Future frontend/server timestamps | Weekly | **Not Measured:** no real employee timing data exists. | **Proposed:** A future target should be based on pilot baseline; no time-savings claim or target is established. |
| AI response-draft acceptance or editing rate | Percentage of displayed response drafts approved for manual use, and separately the percentage edited before approval. | Count displayed drafts, edit events, approval events, and copy events by ticket. | Future agent UI audit events | Weekly | **Not Measured:** no pilot data exists. Automated/browser tests verify controls but do not measure usage behavior. | **Proposed:** Define accepted-use, editing, and suppression targets after a pilot baseline. |
| Ticket resolution time | Median elapsed time from `Submitted` creation to the ticket status first changing to `Resolved`. | Record ticket created/updated timestamps and status history or infer the resolved update timestamp from available status-update data. | SQLite ticket timestamps, with status-history enhancement if required | Daily or weekly; segmented by category | **Not Measured:** no real organizational ticket baseline exists. | **Proposed:** Stakeholders should set targets by category after real baseline measurement. |
| Ticket reassignment or routing accuracy | Not currently implemented as an application capability. | If routing is added, compare recommended and final assigned team with an approved label. | Future routing and assignment records | At pilot and after routing changes | **Not Measured:** no routing feature or organizational baseline exists. | **Proposed future KPI only.** |
| Employee submission usability | Employee reported ease and confidence in completing the issue form/draft flow. | Short optional post-submission survey or moderated usability sessions. | Future employee survey or UAT data | End of pilot and periodic review | **Not Measured:** no real employee or formal UAT result exists. | **Proposed:** Define a locally approved survey scale and target. |

## 3. Verified project evidence

The following are verified technical/synthetic results and are not business-performance claims:

- **Synthetic classifier holdout:** 99.0% overall accuracy, 0.990 macro-average F1, and 100 balanced held-out records across five categories.
- **Synthetic split:** 400 training records and 100 held-out records; 40 training scenario groups and 10 held-out groups; no scenario-family overlap.
- **Retrieval check:** A synthetic external-display query returned `KB-HW-002` as relevant in focused automated coverage.
- **Automated regression:** Most recent verified CI-equivalent run reported 60 passing Python tests and 4 passing JavaScript tests.
- **Fallback controls:** Existing mocked tests verify provider failure fallback and do not require live credentials.
- **Human-control tests:** Existing tests and browser verification cover employee confirmation, agent draft approval/copy, no automatic sending, and manual status updates.
- **Live model evidence:** A summary request returned accepted live Gemini text and an employee assistant check returned accepted live text in controlled synthetic tests; a controlled agent response-draft request timed out. These are limited checks, not reliability statistics.

The synthetic dataset is 500 records with balanced categories. It is not evidence of real demand or real-world model quality.

## 4. Expected benefits and measurement approach

| Potential benefit | Evidence needed | Measurement approach | Status |
|---|---|---|---|
| Employees provide more complete ticket details | Submission field completeness and employee feedback | Compare valid assistant/direct submissions and pilot survey responses with a pre-pilot or prototype baseline | Not measured |
| Employees submit faster | Submission elapsed time | Measure start-to-confirm median time; collect a sufficient pilot sample and compare against an agreed before period | Not measured |
| Agents spend less effort on initial triage | Agent time on queue review and category handling | Time-study or anonymized workflow timestamps comparing like-for-like ticket types | Not measured |
| Agents receive useful response guidance | Draft acceptance/editing and follow-on resolution data | Track display, edit, approval, copy, and later ticket resolution; separately record whether guidance was useful | Not measured |
| Knowledge articles reduce avoidable follow-up | Follow-up/reassignment counts for known article-supported issues | Compare human-labeled issue cohorts with KB use and subsequent clarification need | Not measured |
| LLM output is safer than fallback or non-review | Unsafe-output, prompt-injection, and override rates | Log suppressed/rejected events and have human reviewers label incident severity | Not measured |

No time, cost, or service benefit should be claimed until data is collected and an agreed before-and-after comparison is completed.

## 5. Before-and-after value assessment framework

Use an approved pilot with a clearly defined observation window.

| Dimension | Before state | Pilot/after state | Interpretation |
|---|---|---|---|
| Submission effort | Current or previous supported process: median time, field completeness, abandonment | Same measures for the prototype with synthetic and, later, authorized pilot data | Only report improvement after agreed definitions and sufficient sample size |
| Triage effort | Current category interpretation and queue handling effort | Time to first agent review and category/KB suggestion usefulness | Do not attribute improvement to AI without an appropriate comparison |
| Agent response preparation | Current draft or response preparation effort | Draft display, edit, approval, copy, and handling time | Copying or approval does not prove an employee response was sent or successful |
| Resolution outcome | Real historical resolution time and status | Ticket status and resolution timestamps for like-for-like categories | Separate model performance from business outcomes |
| Safety and review | Current manual review or formal governance baseline | AI fallback, suppression, approval compliance, and incident rates | Require privacy/security review before real-data measurement |
| Employee experience | Existing survey or usability evidence | Optional pilot survey using the same questions | No real baseline or improvement is assumed |

## 6. Current limitations and future measurement requirements

- The 99.0% synthetic category accuracy cannot establish real-world classification performance.
- Retrieval relevance has no independent human-labeled set.
- There is no production authentication, telemetry, audit history, or employee response-sending feature.
- Ticket status timestamps are available, but the current schema does not retain full status-history transitions; resolution-time reporting would require an agreed status-history implementation or data interpretation.
- A live Gemini response-draft timeout is observed; no repeated reliability distribution exists.
- Synthetic tests do not measure employee usability or organizational cost.
- AI acceptance, edit, fallback, and approval rates require future event logging and privacy review.
- Baselines must be collected from an approved process and target values must be agreed by authorized stakeholders.

Future measurement should define denominators, sample sizes, reporting periods, approved data handling, owner responsibilities, and whether human-labeled review sets or pilots are needed. No KPI target in this document is represented as achieved.
