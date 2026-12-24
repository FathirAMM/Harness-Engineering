"""Deterministic rules for the support graph: guardrail and router.

Plain Python with no LLM or LangGraph, so it is fast, free and unit-tested.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

BLOCKED_ANSWER = (
    "I can't help with requests involving passwords, stolen credentials, "
    "or full payment-card information."
)

# Requests we refuse outright (asking for someone else's secrets, card dumps, ...).
DANGEROUS_PATTERNS = [
    r"\b(give|send|tell|share)\s+me\s+(your|his|her|their|the\s+admin'?s?)\s+password",
    r"\bsteal(ing)?\s+(a\s+|the\s+|their\s+|someone'?s\s+)?(password|credentials?|login)",
    r"\bfull\s+(credit\s+|debit\s+)?card\s+numbers?\b",
    r"\b(hack|break)\s+into\s+(an?\s+|someone'?s\s+|their\s+)?account",
]

TECHNICAL_WORDS = {
    "error", "errors", "bug", "bugs", "login", "log in", "api", "install", "installation",
    "code", "server", "technical", "crash", "crashes", "500", "404", "timeout", "password reset",
    "reset password", "setup", "sdk", "token",
}
BILLING_WORDS = {
    "price", "prices", "pricing", "payment", "payments", "refund", "refunds", "bill", "bills",
    "billing", "subscription", "plan", "plans", "charged", "charge", "invoice", "cancel",
    "upgrade", "downgrade", "cost",
}

_CARD_RE = re.compile(r"(?<!\d)(?:\d[ -]?){13,19}(?!\d)")
_PASSWORD_RE = re.compile(r"(?i)\b(password|passcode|pwd)\s*(is|=|:)\s*\S+")


def luhn_ok(number: str) -> bool:
    """True if the digits pass the card checksum (so we don't redact order numbers)."""
    digits = [int(d) for d in number if d.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def redact(text: str) -> tuple[str, list[str]]:
    """Hide card numbers and passwords the customer pasted, before any LLM sees them."""
    found: list[str] = []

    def card(m: re.Match) -> str:
        if luhn_ok(m.group(0)):
            found.append("card number")
            return "[card number removed]"
        return m.group(0)

    text = _CARD_RE.sub(card, text)
    if _PASSWORD_RE.search(text):
        found.append("password")
        text = _PASSWORD_RE.sub(lambda m: f"{m.group(1)} {m.group(2)} [removed]", text)
    return text, found


def is_dangerous(question: str) -> bool:
    q = question.lower()
    return any(re.search(p, q) for p in DANGEROUS_PATTERNS)


def _count(words: set[str], text: str) -> int:
    return sum(1 for w in words if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", text))


def route_question(question: str) -> str:
    """'technical', 'billing' or 'general', by whole-word keyword counts.

    Whole words matter: before, 'api' matched 'happiness' and 'plan' matched
    'explanation'. Ties go to technical (as before).
    """
    q = question.lower()
    tech, bill = _count(TECHNICAL_WORDS, q), _count(BILLING_WORDS, q)
    if tech == 0 and bill == 0:
        return "general"
    return "technical" if tech >= bill else "billing"


@dataclass
class GuardrailResult:
    blocked: bool
    question: str
    redacted: list[str] = field(default_factory=list)


def check(question: str) -> GuardrailResult:
    clean, found = redact(question)
    return GuardrailResult(blocked=is_dangerous(question), question=clean, redacted=found)
