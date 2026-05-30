"""
utils/text_cleaner.py
---------------------
Cleans raw transaction description strings before they are sent to the
OpenAI classifier or stored in MongoDB.

Removes:
- Excessive whitespace and newlines
- Reference numbers / UTR numbers that add noise
- Repeated separators
- Control characters

The goal is a concise, human-readable description that gives the AI
the most signal with the least noise.
"""

import re
from loguru import logger


# Patterns to strip from descriptions (non-destructive — order matters)
_CLEANUP_RULES: list[tuple[str, str]] = [
    # UTR / reference numbers: "UTR123456789012" or "Ref No: 123456"
    (r"\bUTR\s*[A-Z0-9]{10,22}\b", ""),
    (r"\b(?:Ref(?:erence)?\.?\s*(?:No\.?|Number)?|Txn\s*(?:ID|No)\.?)\s*[:\-]?\s*[A-Z0-9]{6,22}\b", "", ),
    # NEFT/IMPS/RTGS prefixes with codes: "NEFT/000123/..."
    (r"\b(NEFT|IMPS|RTGS|UPI|NACH)\s*[/\-]\s*\d{6,15}\b", r"\1"),
    # Bank-generated transaction IDs in brackets: [TXN12345]
    (r"\[[A-Z0-9]{5,20}\]", ""),
    # Consecutive slashes or pipes
    (r"[/|]{2,}", " "),
    # Multiple spaces / tabs
    (r"[ \t]{2,}", " "),
    # Trailing/leading punctuation
    (r"^[\s\-/|:,]+|[\s\-/|:,]+$", ""),
]

_COMPILED_RULES = [(re.compile(pat, re.IGNORECASE), repl) for pat, repl in _CLEANUP_RULES]

# Max length for a description sent to the AI
MAX_DESC_LENGTH = 200


def clean_description(raw: str) -> str:
    """
    Clean a raw transaction description for AI classification.
    Returns a stripped, normalized string.
    """
    if not raw:
        return ""

    text = str(raw).strip()

    # Remove control characters
    text = re.sub(r"[\x00-\x1F\x7F]", " ", text)

    # Apply cleanup rules
    for pattern, replacement in _COMPILED_RULES:
        text = pattern.sub(replacement, text)

    # Normalize whitespace
    text = " ".join(text.split())

    # Truncate
    if len(text) > MAX_DESC_LENGTH:
        text = text[:MAX_DESC_LENGTH].rsplit(" ", 1)[0]

    return text.strip()


def clean_descriptions_batch(descriptions: list[str]) -> list[str]:
    """Clean a list of descriptions. Returns a new list."""
    return [clean_description(d) for d in descriptions]
