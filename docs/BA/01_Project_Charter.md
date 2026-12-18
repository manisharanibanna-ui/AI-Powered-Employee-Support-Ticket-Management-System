# Project Charter: AI-Powered Employee Support Ticket Management System

**Document status:** Initial draft for stakeholder review
**Project status:** Proposed; scope, ownership, and delivery approach require confirmation

## 1. Project Background

Employees rely on IT services and equipment to carry out their work. When an employee experiences a hardware failure, software issue, network problem, or access difficulty, they need a clear way to request support and understand what happens next.

This project proposes an AI-powered employee support ticket management system to provide a consistent support-request experience and help IT support teams manage incoming work. The organization’s existing support processes, tools, volumes, and service performance have not yet been confirmed.

## 2. Business Problem Statement

Employees may lack a consistent, transparent way to report IT support needs and track their resolution. Support staff may have to interpret requests, determine priority and ownership, and communicate progress using processes or tools that have not been assessed for this project.

The resulting business problem to validate is whether the current support process creates avoidable effort, delays, limited request visibility, or difficulty identifying recurring issues. The project will investigate these needs before confirming detailed requirements or expected benefits.

## 3. Target Users and Stakeholders

### Target users

- **Employees/requesters:** Submit IT support requests, provide relevant details, and follow progress.
- **IT support agents:** Review, prioritize, assign, update, and resolve requests.
- **Support team leads:** Monitor queues, workload, service performance, and recurring themes.

### Stakeholders

- Business sponsor and project owner — **to be identified**
- IT service management and support leadership
- IT support agents and service desk administrators
- Employees representing different roles and locations
- Information security, privacy, and compliance representatives
- IT platform, identity, and integration owners
- Human resources or internal communications, where employee-facing change support is needed

Stakeholder roles and decision rights are assumptions to confirm during project initiation.

## 4. Current Business Challenges

The following are potential challenges to validate through discovery; they are not confirmed findings:

- Support requests may arrive through multiple channels or in inconsistent formats.
- Requests may not contain enough information for support staff to diagnose or route them efficiently.
- Employees may have limited visibility into request ownership, status, or expected next steps.
- Prioritization and assignment may rely on manual interpretation or vary between teams.
- Support teams may have difficulty identifying repeat issues and demand patterns across tickets.
- Existing knowledge or self-service guidance may be difficult for employees to find at the point of need.

## 5. Project Objectives

- Understand employee and support-team needs, current workflows, and existing tools.
- Define a consistent, accessible process for submitting and managing IT support requests.
- Improve visibility of request status and ownership for employees and support staff.
- Assess where AI assistance could reduce repetitive triage effort while keeping decisions reviewable by support staff.
- Define security, privacy, accessibility, operational, and integration requirements before implementation.
- Establish baseline measures and agreed targets for evaluating outcomes after launch.

## 6. Proposed Solution

The proposed solution is a centralized employee support ticket management system with an employee-facing request experience and a support-team workspace. It may use AI to assist with request categorization, summarization, routing recommendations, or relevant knowledge suggestions.

AI-generated recommendations should be transparent and subject to human review where they affect prioritization, assignment, or resolution. The system should not make unsupported promises about resolution times or automatically take sensitive access or security actions. The final AI capabilities and automation boundaries are subject to feasibility, risk, and stakeholder review.

## 7. Initial Functional Scope

The initial scope for requirements discovery and solution evaluation includes:

- Employee submission of IT support requests, including hardware, software, network, and access issues.
- Collection of relevant request details, attachments where permitted, and contact or asset context where available.
- Ticket identification, categorization, status tracking, and request history.
- Support-team queue management, assignment, prioritization, and status updates.
- Notifications to employees about receipt, material status changes, and requests for additional information.
- Searchable support knowledge and, subject to validation, AI-assisted suggestions based on request content.
- AI-assisted categorization, summarization, or routing recommendations with agent review and correction.
- Basic operational reporting on ticket volumes, categories, status, handling, and outcomes, subject to data availability.
- Administrative configuration of categories, queues, and workflow rules by authorized personnel.

This list is an initial scope proposal, not a commitment that these features will be delivered. Detailed requirements and release boundaries remain to be agreed.

## 8. Out-of-Scope Items

Unless separately approved, the project does not include:

- Replacing or redesigning all IT service management, asset management, identity, or monitoring platforms.
- Direct remediation of employee devices, networks, or accounts by the ticket system.
- Automated granting, revocation, or modification of employee access.
- Employee HR, payroll, facilities, or other non-IT case management.
- Unreviewed AI decisions that close tickets, make security-sensitive changes, or determine employment-related outcomes.
- Migration of historical tickets or knowledge content before data quality, value, and migration requirements are assessed.
- Commitments to specific response or resolution times, savings, staffing changes, or service improvements before baselines and targets are approved.

## 9. Business Assumptions

- The organization has an IT support function responsible for receiving and resolving employee IT issues.
- Employees need a clear channel to submit requests and receive progress updates.
- Support staff will participate in discovery and validate proposed workflows.
- An AI-enabled approach is being considered, but its use must be justified against business value, accuracy, privacy, security, and operational risk.
- Existing systems, data sources, policies, and integration capabilities may be available; their suitability has not been verified.
- The organization will identify an accountable sponsor, product owner, and subject-matter representatives.

These assumptions require confirmation with stakeholders.

## 10. Constraints and Dependencies

### Potential constraints

- Security, privacy, records-retention, and regulatory requirements may limit the data collected or processed, including by AI services.
- AI outputs may be inaccurate or inconsistent and will require evaluation, monitoring, and appropriate human oversight.
- Accessibility, usability, and support for the organization’s employee population must be addressed.
- Delivery scope and timing may be constrained by available budget, staff capacity, procurement, and platform choices; these have not been confirmed.
- Any service expectations or prioritization rules must align with approved IT policies and operational capacity.

### Dependencies

- Stakeholder confirmation of the current support process, pain points, and desired outcomes.
- Identification of existing service desk, identity, notification, knowledge, and asset systems and their integration options.
- Security, privacy, legal/compliance, and AI governance review before selecting or using AI services.
- Availability and quality of ticket, knowledge, and operational data needed for requirements and baseline measurement.
- Agreement on ownership, escalation paths, support operations, and post-launch administration.

## 11. Proposed Success Metrics

Baselines, definitions, data sources, reporting cadence, and target values must be established and approved before implementation or pilot evaluation. No current performance figures or expected results are assumed.

- **Request completion rate:** Proportion of submitted requests that contain the information required for triage.
- **Time to first meaningful response:** Elapsed time from request submission to the first substantive support-team response.
- **Time to resolution:** Elapsed time from submission to resolution, segmented by issue category and priority where appropriate.
- **Routing accuracy:** Proportion of tickets initially assigned to the appropriate support queue or team, measured using an agreed definition.
- **Reassignment rate:** Proportion of tickets reassigned after initial routing.
- **Employee experience:** Requester feedback on ease of submission, status visibility, and support experience.
- **Support-team experience:** Agent feedback on workflow usability and usefulness of AI-assisted recommendations.
- **AI assistance quality:** Accuracy and acceptance or correction rates for AI-generated categories, summaries, routing recommendations, or knowledge suggestions, measured separately by use case.
- **Operational visibility:** Availability and completeness of agreed reporting on ticket volumes, statuses, categories, and outcomes.
- **Safety and governance:** Review of AI-related errors, inappropriate recommendations, privacy or security incidents, and human override patterns against agreed thresholds and escalation procedures.

Metric targets and any go/no-go thresholds are **to be defined with stakeholders** after discovery and baseline assessment.
