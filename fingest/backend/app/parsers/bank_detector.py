"""
parsers/bank_detector.py
-------------------------
Lightweight keyword-based bank detection from raw statement text.
Returns the identified bank name as a string.
"""

import re
from loguru import logger


# Each entry: (bank_name, list_of_keywords_or_patterns)
BANK_SIGNATURES: list[tuple[str, list[str]]] = [
    ("HDFC",   ["hdfc bank", "hdfcbank", "hdfc"]),
    ("ICICI",  ["icici bank", "icicibank", "icici"]),
    ("SBI",    ["state bank of india", "sbi"]),
    ("Axis",   ["axis bank", "axisbank"]),
    ("Kotak",  ["kotak mahindra", "kotak bank", "kotak"]),
    ("Yes",    ["yes bank", "yesbank"]),
    ("PNB",    ["punjab national bank", "pnb"]),
    ("Canara", ["canara bank"]),
    ("BOB",    ["bank of baroda", "bob"]),
    ("IndusInd", ["indusind bank", "indusind"]),
    ("IDFC",   ["idfc first bank", "idfc"]),
]


def detect_bank(text: str) -> str:
    """
    Scan statement text for bank name signatures.
    Returns the matched bank name or "Unknown".
    """
    if not text:
        return "Unknown"

    normalized = text.lower()

    for bank_name, keywords in BANK_SIGNATURES:
        for kw in keywords:
            if kw in normalized:
                logger.debug(f"Detected bank: {bank_name}")
                return bank_name

    logger.warning("Could not detect bank from text.")
    return "Unknown"
