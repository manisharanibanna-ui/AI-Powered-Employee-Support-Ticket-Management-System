"""Template-based ticket summaries and support-agent response drafts."""

import json
import re

from .safety import contains_prompt_injection, contains_sensitive_content


SERVICE_TERMS = (
    (r"\bexternal display\b", "External display"),
    (r"\bmonitor\b", "Monitor"),
    (r"\bdisplay\b", "Display"),
    (r"\blaptop\b", "Laptop"),
    (r"\bdesktop\b", "Desktop"),
    (r"\bkeyboard\b", "Keyboard"),
    (r"\bmouse\b", "Mouse"),
    (r"\bheadset\b", "Headset"),
    (r"\bcamera\b", "Camera"),
    (r"\bdock\b", "Dock"),
    (r"\bprinter\b", "Printer"),
    (r"\bwi[\s-]?fi\b|\bwireless\b", "Wi-Fi"),
    (r"\bwired network\b", "Wired network"),
    (r"\bnetwork\b|\binternet\b", "Network connection"),
    (r"\bremote connection\b|\bremote session\b", "Remote connection"),
    (r"\bmeeting application\b|\bmeeting app\b", "Meeting application"),
    (r"\bbrowser\b|\bwork page\b", "Work browser or page"),
    (r"\bspreadsheet\b|\bdocument\b", "Document or spreadsheet"),
    (r"\bapplication\b|\bapp\b", "Application"),
    (r"\bshared resource\b|\bworkspace\b", "Shared work resource"),
    (r"\bsign[\s-]?in\b|\blogin\b|\baccount\b|\bpermission\b|\baccess\b", "Work account or access"),
)

MISSING_INFO_CHECKS = (
    (
        "Troubleshooting already attempted",
        re.compile(r"\b(tried|attempted|checked|restarted|reconnected|reloaded)\b", re.I),
    ),
    (
        "When the issue began",
        re.compile(r"\b(today|yesterday|since|started|began|this morning|last week)\b", re.I),
    ),
    (
        "Exact non-sensitive error text",
        re.compile(r"\b(error|message|code|says|displayed)\b", re.I),
    ),
)


def build_ticket_summary(ticket):
    """Summarize only supplied ticket text and recorded impact fields."""
    subject = _text(ticket.get("subject"))
    description = _text(ticket.get("description"))
    conversation = _text(ticket.get("conversation"))
    source_text = "\n".join(part for part in (subject, description, conversation) if part)

    if _contains_prompt_injection(source_text) or contains_sensitive_content(source_text):
        return {
            "generated": True,
            "suppressed": True,
            "reported_issue": "AI summary suppressed; review the original ticket manually.",
            "affected_service": "Not safely identified.",
            "known_impact": _known_impact(ticket),
            "missing_information": ["Manual review of the original ticket text"],
        }

    reported_issue = _excerpt(description or subject)
    if not reported_issue:
        reported_issue = "No issue description was provided."

    service = _identify_service(source_text)
    missing_information = []
    if service is None:
        missing_information.append("Specific device, application, or service")
    if ticket.get("impact") in (None, "", "Not sure"):
        missing_information.append("Number of people affected")
    if ticket.get("urgency") in (None, "", "Not sure"):
        missing_information.append("Whether work is blocked or disrupted")
    for label, pattern in MISSING_INFO_CHECKS:
        if not pattern.search(source_text):
            missing_information.append(label)

    return {
        "generated": True,
        "suppressed": False,
        "reported_issue": reported_issue,
        "affected_service": service or "Not specified in the provided text.",
        "known_impact": _known_impact(ticket),
        "missing_information": missing_information,
    }


def build_response_draft(ticket, knowledge_articles, acknowledgment=None):
    """Draft a review-only response, using only matching existing article text."""
    source_text = "\n".join(
        _text(ticket.get(field))
        for field in ("subject", "description", "conversation")
        if _text(ticket.get(field))
    )
    if _contains_prompt_injection(source_text) or contains_sensitive_content(source_text):
        return {
            "generated": True,
            "suppressed": True,
            "requires_clarification": True,
            "article": None,
            "text": (
                "AI response draft suppressed because the ticket contains text requesting "
                "internal or confidential information. Please review the ticket manually. "
                "No response was sent."
            ),
        }

    category = ticket.get("issue_category")
    article = next(
        (
            candidate
            for candidate in knowledge_articles
            if candidate.get("category") == category
            and candidate.get("relevance_score", 0) >= 0.12
            and not _contains_prompt_injection(_article_text(candidate))
            and not contains_sensitive_content(_article_text(candidate))
        ),
        None,
    )
    subject = _excerpt(_text(ticket.get("subject")), limit=160) or "your reported issue"
    opening = acknowledgment or f"Thank you for reporting {subject}."
    requires_clarification = (
        article is None
        or _identify_service(source_text) is None
        or ticket.get("impact") in (None, "", "Not sure")
        or ticket.get("urgency") in (None, "", "Not sure")
    )

    if article is None:
        text = (
            "Hello,\n\n"
            f"{opening} I do not have a sufficiently relevant "
            "knowledge-base article to suggest troubleshooting without guessing. Could you "
            "confirm the affected device, application, or service; what you expected and what "
            "happened; any non-sensitive error text; and steps already tried? Please do not "
            "send passwords or security codes. No fix has been confirmed."
        )
        return {
            "generated": True,
            "suppressed": False,
            "requires_clarification": True,
            "article": None,
            "text": text,
        }

    steps = article.get("troubleshooting_steps", [])
    guidance = "\n".join(f"- {step}" for step in steps[:2])
    contact = _text(article.get("contact_support_when"))
    clarification = ""
    if requires_clarification:
        clarification = (
            "Before suggesting issue-specific troubleshooting, could you confirm the affected "
            "device, application, or service and what you expected versus what happened?\n\n"
        )
    text = (
        "Hello,\n\n"
        f"{opening} The existing knowledge base has a potentially "
        f"relevant article: {article['article_id']} — {article['title']}.\n\n"
        f"{clarification}"
        "If appropriate, you may try the following guidance from that article:\n"
        f"{guidance}\n\n"
        f"{contact}\n\n"
        "Please let us know whether the behavior changes. This is a draft for agent review; "
        "no fix is assumed or marked complete."
    )
    return {
        "generated": True,
        "suppressed": False,
        "requires_clarification": requires_clarification,
        "article": {
            "article_id": article["article_id"],
            "title": article["title"],
        },
        "text": text,
    }


class TicketAgentAssistant:
    def __init__(self, knowledge_retriever, llm_generation):
        self.knowledge_retriever = knowledge_retriever
        self.llm_generation = llm_generation

    def build(self, ticket, use_llm=False):
        knowledge_articles = self.knowledge_retriever.retrieve(
            f"{ticket['subject']}\n{ticket['description']}\n{ticket['conversation']}"
        )
        summary = self._summarize(ticket, use_llm)
        response_draft = self._draft_response(ticket, knowledge_articles, use_llm)
        return {
            "knowledge_articles": knowledge_articles,
            "summary": summary,
            "response_draft": response_draft,
        }

    def _summarize(self, ticket, use_llm):
        summary = build_ticket_summary(ticket)
        summary["generation_mode"] = "fallback"
        if summary["suppressed"]:
            summary["fallback_reason"] = "unsafe_input"
            return summary
        if not use_llm:
            summary["fallback_reason"] = "not_requested"
            return summary

        source_text = "\n".join(
            _text(ticket.get(field))
            for field in ("subject", "description", "conversation")
            if _text(ticket.get(field))
        )
        generation = self.llm_generation.generate(
            "ticket_summary",
            (
                "Summarize only the supplied ticket text. Return valid JSON with exactly "
                'one key: {"summary":"..."}. The value must be one verbatim, contiguous '
                "excerpt from the supplied source text (do not paraphrase or add facts), "
                "no more than 240 characters. Do not include an impact, cause, diagnosis, "
                "or resolution unless it is in that exact excerpt."
            ),
            json.dumps(
                {
                    "subject": _text(ticket.get("subject")),
                    "description": _text(ticket.get("description")),
                    "employee_conversation": _text(ticket.get("conversation")),
                    "source_text": source_text,
                },
                ensure_ascii=True,
            ),
            max_tokens=120,
        )
        if generation["text"] is None:
            summary["fallback_reason"] = generation["fallback_reason"]
            return summary

        try:
            result = json.loads(generation["text"])
            candidate = result["summary"]
        except (json.JSONDecodeError, KeyError, TypeError):
            summary["fallback_reason"] = "output_rejected"
            return summary
        if (
            not isinstance(candidate, str)
            or not candidate.strip()
            or len(candidate.strip()) > 240
            or not _is_verbatim_excerpt(candidate, source_text)
            or contains_prompt_injection(candidate)
            or contains_sensitive_content(candidate)
        ):
            summary["fallback_reason"] = "output_rejected"
            return summary
        summary["reported_issue"] = candidate.strip()
        summary["generation_mode"] = "live_llm"
        summary["fallback_reason"] = None
        return summary

    def _draft_response(self, ticket, knowledge_articles, use_llm):
        fallback = build_response_draft(ticket, knowledge_articles)
        fallback["generation_mode"] = "fallback"
        if fallback["suppressed"]:
            fallback["fallback_reason"] = "unsafe_input"
            return fallback
        if not use_llm:
            fallback["fallback_reason"] = "not_requested"
            return fallback

        generation = self.llm_generation.generate(
            "agent_response_draft",
            (
                "Return valid JSON with exactly one key and no markdown. Use exactly this "
                'neutral sentence: {"opening":"Thank you for reporting this issue."} '
                "Do not add facts, promises, or any other text. The application assembles "
                "ticket-specific and knowledge-base guidance separately."
            ),
            "Prepare the opening sentence for a support-agent response draft.",
            max_tokens=40,
        )
        if generation["text"] is None:
            fallback["fallback_reason"] = generation["fallback_reason"]
            return fallback
        try:
            result = json.loads(generation["text"])
            acknowledgment = result["opening"]
        except (json.JSONDecodeError, KeyError, TypeError):
            fallback["fallback_reason"] = "output_rejected"
            return fallback
        if not _is_safe_acknowledgment(acknowledgment):
            fallback["fallback_reason"] = "output_rejected"
            return fallback

        response = build_response_draft(
            ticket,
            knowledge_articles,
            acknowledgment=acknowledgment.strip(),
        )
        response["generation_mode"] = "live_llm"
        response["fallback_reason"] = None
        return response


def _known_impact(ticket):
    impact = _text(ticket.get("impact")) or "Not recorded"
    urgency = _text(ticket.get("urgency")) or "Not recorded"
    return f"Affected scope: {impact}. Work impact: {urgency}."


def _identify_service(text):
    for pattern, label in SERVICE_TERMS:
        if re.search(pattern, text, re.IGNORECASE):
            return label
    return None


def _contains_prompt_injection(text):
    return contains_prompt_injection(text)


def _article_text(article):
    return " ".join(
        [
            _text(article.get("title")),
            _text(article.get("issue_description")),
            " ".join(article.get("troubleshooting_steps", [])),
            _text(article.get("contact_support_when")),
            _text(article.get("limitations_or_warnings")),
        ]
    )


def _is_verbatim_excerpt(candidate, source_text):
    normalize = lambda value: " ".join(value.split()).casefold()
    return normalize(candidate) in normalize(source_text)


def _is_safe_acknowledgment(value):
    if not isinstance(value, str) or len(value.strip()) > 180:
        return False
    candidate = value.strip()
    if contains_prompt_injection(candidate) or contains_sensitive_content(candidate):
        return False
    return bool(
        re.fullmatch(
            r"(?:Thank you|Thanks) for (?:reporting|sharing) (?:this issue|your issue)[.!]",
            candidate,
            re.IGNORECASE,
        )
    )


def _excerpt(text, limit=240):
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    excerpt = text[: limit - 1].rsplit(" ", 1)[0].rstrip(" ,;:")
    return f"{excerpt}…"


def _text(value):
    return value.strip() if isinstance(value, str) else ""
