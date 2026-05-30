"""
parsers/metadata_extractor.py
------------------------------
Regex-based extraction of account holder name and account number
from raw statement text.

Extended to cover:
- ICICI Bank: "Account Holder Name :" / "Name :" / "Account No :"
- HDFC Bank: "Account Holder Name" / "Account Number"
- SBI: "Account Name" / "Account Number"
- Axis: "Name" / "Account No"
- Kotak: "Customer Name" / "Account Number"
- Generic patterns for any Indian bank
"""

import re
from loguru import logger


# ─────────────────────────────────────────────
# Account holder name patterns (ordered by specificity)
# ─────────────────────────────────────────────

NAME_PATTERNS = [
    # "Account Holder Name : Somin Shah" (HDFC / ICICI)
    r"account\s*holder(?:\s*name)?\s*[:\-]\s*([A-Za-z][A-Za-z\s]{2,50})",
    # "Customer Name : Rahul Mehta" (Kotak / Axis)
    r"customer\s*name\s*[:\-]\s*([A-Za-z][A-Za-z\s]{2,50})",
    # "Account Name : Priya Patel" (SBI)
    r"account\s*name\s*[:\-]\s*([A-Za-z][A-Za-z\s]{2,50})",
    # "Name : XYZ" (generic)
    r"(?<!\w)name\s*[:\-]\s*([A-Za-z][A-Za-z\s]{2,50})",
    # "MR. AMIT SHARMA" / "Mrs. Priya Patel"
    r"\b(?:Mr|Mrs|Ms|Dr|Miss)\.?\s+([A-Za-z][A-Za-z\s]{2,40})\b",
    # "Joint Account Holder : Name"
    r"joint\s*(?:account\s*holder)?\s*[:\-]\s*([A-Za-z][A-Za-z\s]{2,50})",
]

# ─────────────────────────────────────────────
# Account number patterns
# ─────────────────────────────────────────────

ACCOUNT_NO_PATTERNS = [
    # "Account No : XXXX1234" or "Account No. : 001234567890"
    r"account\s*no\.?\s*[:\-]?\s*([\dXx*]{4,20})",
    # "Account Number : 001234567890"
    r"account\s*number\s*[:\-]?\s*([\dXx*]{6,20})",
    # "A/C No: 001234567890"
    r"a/c\s*(?:no\.?|number)\s*[:\-]?\s*([\dXx*]{4,20})",
    # "Acct No: XXXXXX1234"
    r"acct\.?\s*no\.?\s*[:\-]?\s*([\dXx*]{4,20})",
    # "Account : XXXXXX7890" (with masking)
    r"account\s*[:\-]\s*([X*\dxX]{6,20})",
    # Standalone 9–16 digit number (last resort)
    r"\b(\d{9,16})\b",
]


def _is_valid_name(name: str) -> bool:
    """Sanity check that extracted string looks like a real person/company name."""
    name = name.strip()
    if len(name) < 3 or len(name) > 60:
        return False
    # Must be mostly letters and spaces
    letter_ratio = sum(1 for c in name if c.isalpha() or c == " ") / len(name)
    if letter_ratio < 0.8:
        return False
    # Must not be a known header keyword
    bad_words = {
        "statement", "account", "bank", "branch", "period", "date",
        "from", "ifsc", "balance", "transaction", "customer", "limited",
        "debit", "credit", "opening", "closing", "narration",
    }
    first_word = name.strip().split()[0].lower()
    if first_word in bad_words:
        return False
    return True


def extract_account_holder_name(text: str) -> str:
    """
    Attempt to extract the account holder name from raw text.
    Returns empty string if not found or if extracted value fails sanity check.
    """
    if not text:
        return ""

    # Try each pattern against each line, then the full text
    for pattern in NAME_PATTERNS:
        # Line-by-line (more precise for multi-line headers)
        for line in text.splitlines():
            match = re.search(pattern, line, re.IGNORECASE)
            if match:
                candidate = match.group(1).strip()
                # Remove trailing noise (digits, punctuation)
                candidate = re.sub(r"[\d\.:,;]+$", "", candidate).strip()
                if _is_valid_name(candidate):
                    logger.debug(f"Extracted name: {candidate!r}")
                    return candidate.title()

        # Full text fallback
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            candidate = match.group(1).strip()
            candidate = re.sub(r"[\d\.:,;]+$", "", candidate).strip()
            if _is_valid_name(candidate):
                logger.debug(f"Extracted name (full-text): {candidate!r}")
                return candidate.title()

    logger.warning("Could not extract account holder name via regex.")
    return ""


def extract_account_number(text: str) -> str:
    """
    Attempt to extract the account number from raw text.
    Returns empty string if not found.
    """
    if not text:
        return ""

    for pattern in ACCOUNT_NO_PATTERNS:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            acct = match.group(1).strip()
            logger.debug(f"Extracted account number: {acct!r}")
            return acct

    logger.warning("Could not extract account number via regex.")
    return ""
