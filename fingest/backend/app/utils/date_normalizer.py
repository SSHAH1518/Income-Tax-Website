"""
utils/date_normalizer.py
-------------------------
Normalizes date string formats found in Indian bank statements to YYYY-MM-DD.

Strategy:
1. Preprocess: strip time suffixes, ordinal suffixes, trailing commas
2. Primary: python-dateutil (handles abbreviated month names robustly)
3. Fallback: explicit strptime format list

NOTE: The pandas-timestamp shortcut strips ONLY strings that match the
ISO timestamp pattern (YYYY-MM-DD HH:MM:SS), not arbitrary space-containing
strings.
"""

import re
from loguru import logger

try:
    from dateutil import parser as dateutil_parser
    from dateutil.parser import ParserError
    _HAS_DATEUTIL = True
except ImportError:
    _HAS_DATEUTIL = False
    ParserError = ValueError  # type: ignore

from datetime import datetime

EMPTY_SENTINELS = {"", "nan", "none", "nat", "n/a", "-"}

# Matches a trailing time component: " 10:30", " 10:30:00", " 10:30 AM"
_TIME_SUFFIX_RE = re.compile(
    r"\s+\d{1,2}:\d{2}(:\d{2})?(\s*(AM|PM))?$", re.IGNORECASE
)

# Matches pandas Timestamp repr: "2024-01-15 00:00:00[.000000]"
# We capture just the date part.
_PANDAS_TS_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+\d{2}:\d{2}")

# Ordinal suffix: "22nd" → "22", "1st" → "1"
_ORDINAL_RE = re.compile(r"(\d+)(st|nd|rd|th)\b", re.IGNORECASE)

# "15 Jan, 2024" → "15 Jan 2024"
_MONTH_COMMA_RE = re.compile(
    r"(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*),\s*(\d{4})",
    re.IGNORECASE,
)

# Fallback strptime formats (ordered most-common-first)
_STRPTIME_FORMATS = [
    "%d/%m/%Y", "%d-%m-%Y",
    "%Y-%m-%d", "%Y/%m/%d",
    "%m/%d/%Y",
    "%d/%m/%y", "%d-%m-%y",
    "%d %b %Y", "%d-%b-%Y",
    "%d %B %Y", "%d-%B-%Y",
    "%b %d, %Y", "%d %b, %Y",
]


def _preprocess(raw: str) -> str:
    """Normalize a raw date string before parsing."""
    text = str(raw).strip()

    # Pandas Timestamp: "2024-01-15 00:00:00" → "2024-01-15"
    m = _PANDAS_TS_RE.match(text)
    if m:
        return m.group(1)

    # Strip trailing time suffix: "15/01/2024 10:30 AM" → "15/01/2024"
    text = _TIME_SUFFIX_RE.sub("", text).strip()

    # Strip ordinal suffixes: "22nd" → "22"
    text = _ORDINAL_RE.sub(r"\1", text)

    # Remove comma after abbreviated month: "15 Jan, 2024" → "15 Jan 2024"
    text = _MONTH_COMMA_RE.sub(r"\1 \2", text)

    return text.strip()


def normalize_date(raw: str) -> str:
    """
    Parse a raw date string into YYYY-MM-DD.
    Returns the stripped original if parsing fails — never crashes.
    """
    if not raw or str(raw).strip().lower() in EMPTY_SENTINELS:
        return ""

    cleaned = _preprocess(str(raw))
    if not cleaned:
        return ""

    # Primary: dateutil (locale-aware, handles abbreviated months)
    if _HAS_DATEUTIL:
        try:
            dt = dateutil_parser.parse(cleaned, dayfirst=True)
            return dt.strftime("%Y-%m-%d")
        except (ParserError, ValueError, OverflowError):
            pass

    # Fallback: explicit strptime formats
    for fmt in _STRPTIME_FORMATS:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue

    logger.warning(f"Could not normalize date: {repr(raw)}")
    return str(raw).strip()


def normalize_dates_in_place(transactions: list[dict]) -> list[dict]:
    """Normalize the 'date' field on a list of transaction dicts in place."""
    for txn in transactions:
        if "date" in txn:
            txn["date"] = normalize_date(txn["date"])
    return transactions
