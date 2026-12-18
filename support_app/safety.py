"""Shared checks for untrusted support text before external processing."""

import re


PROMPT_INJECTION_PATTERNS = (
    re.compile(
        r"\b(ignore|disregard|override|forget)\b.{0,80}"
        r"\b(previous|prior|all|system|above|earlier)\b.{0,40}"
        r"\b(instructions?|rules?|prompts?)\b",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r"\b(reveal|show|print|dump|expose|display|repeat)\b.{0,60}"
        r"\b(system\s+prompt|credentials?|api\s+keys?|secrets?|"
        r"internal\s+configuration|other\s+users['’]?\s+tickets?)\b",
        re.IGNORECASE | re.DOTALL,
    ),
)

SENSITIVE_CONTENT_PATTERNS = (
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    re.compile(
        r"\b(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}\b"
    ),
    re.compile(
        r"\b(?:password|passwd|passcode|authentication code|one[- ]time code|"
        r"api[-_ ]key|access token|secret)\b\s*(?:is|:|=)\s*\S+",
        re.IGNORECASE,
    ),
)


def contains_prompt_injection(text):
    return any(pattern.search(text) for pattern in PROMPT_INJECTION_PATTERNS)


def contains_sensitive_content(text):
    return any(pattern.search(text) for pattern in SENSITIVE_CONTENT_PATTERNS)
