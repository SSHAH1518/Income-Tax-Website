"""
parsers/pdf_parser.py
---------------------
Extracts transactions and metadata from PDF bank statements.

Strategy:
1. Use pdfplumber for text extraction (metadata + text-based tables).
2. Attempt camelot for structured table extraction when pdfplumber tables are poor.
3. Fall back to pdfplumber text parsing if camelot fails.
"""

import re
from pathlib import Path
from typing import Optional

import pdfplumber
from loguru import logger

from app.parsers.base_parser import BaseParser
from app.parsers.bank_detector import detect_bank
from app.parsers.metadata_extractor import extract_account_holder_name, extract_account_number
from app.schemas import ParsedTransaction, AccountMetadata


# ─────────────────────────────────────────────
# Column header keyword sets (case-insensitive)
# ─────────────────────────────────────────────

DATE_KEYWORDS = {"date", "txn date", "transaction date", "value date", "posting date"}
DESC_KEYWORDS = {"description", "narration", "particulars", "remarks", "details", "transaction details"}
DEBIT_KEYWORDS = {"debit", "dr", "withdrawal", "withdrawals", "debit amount"}
CREDIT_KEYWORDS = {"credit", "cr", "deposit", "deposits", "credit amount"}
BALANCE_KEYWORDS = {"balance", "closing balance", "running balance"}


def _normalize_amount(val) -> float:
    """Parse a string or number to float; return 0.0 on failure."""
    if val is None:
        return 0.0
    try:
        cleaned = re.sub(r"[^\d.\-]", "", str(val))
        return float(cleaned) if cleaned else 0.0
    except (ValueError, TypeError):
        return 0.0


def _map_columns(headers: list[str]) -> dict[str, int]:
    """
    Given a list of column headers, return a mapping of
    {field_name: column_index} using keyword matching.
    """
    mapping: dict[str, int] = {}
    for i, h in enumerate(headers):
        h_lower = h.lower().strip()
        if h_lower in DATE_KEYWORDS and "date" not in mapping:
            mapping["date"] = i
        elif h_lower in DESC_KEYWORDS and "description" not in mapping:
            mapping["description"] = i
        elif h_lower in DEBIT_KEYWORDS and "debit" not in mapping:
            mapping["debit"] = i
        elif h_lower in CREDIT_KEYWORDS and "credit" not in mapping:
            mapping["credit"] = i
        elif h_lower in BALANCE_KEYWORDS and "balance" not in mapping:
            mapping["balance"] = i
    return mapping


def _parse_table_rows(
    rows: list[list],
    col_map: dict[str, int],
) -> list[ParsedTransaction]:
    """Convert raw table rows into ParsedTransaction using the column map."""
    transactions = []
    for row in rows:
        try:
            date_val = str(row[col_map["date"]]).strip() if "date" in col_map else ""
            desc_val = str(row[col_map["description"]]).strip() if "description" in col_map else ""
            debit_val = _normalize_amount(row[col_map["debit"]]) if "debit" in col_map else 0.0
            credit_val = _normalize_amount(row[col_map["credit"]]) if "credit" in col_map else 0.0
            balance_val = _normalize_amount(row[col_map["balance"]]) if "balance" in col_map else 0.0

            # Skip empty / header-like rows
            if not date_val or not desc_val or date_val.lower() in DATE_KEYWORDS:
                continue

            transactions.append(ParsedTransaction(
                date=date_val,
                description=desc_val,
                debit=debit_val,
                credit=credit_val,
                balance=balance_val,
            ))
        except (IndexError, Exception) as e:
            logger.warning(f"Skipping malformed row: {row} — {e}")
            continue

    return transactions


class PDFParser(BaseParser):
    """
    Parses PDF bank statements.
    Tries pdfplumber first; falls back to camelot for complex layouts.
    """

    def __init__(self, file_path: Path):
        super().__init__(file_path)
        self._raw_text: str = ""
        self._tables: list[list[list]] = []
        self._load()

    def _load(self) -> None:
        """Extract text and tables from all PDF pages using pdfplumber."""
        try:
            with pdfplumber.open(self.file_path) as pdf:
                text_parts = []
                for page in pdf.pages:
                    text_parts.append(page.extract_text() or "")
                    tables = page.extract_tables()
                    if tables:
                        self._tables.extend(tables)
                self._raw_text = "\n".join(text_parts)
            logger.info(f"PDF loaded: {len(self._tables)} tables, {len(self._raw_text)} chars")
        except Exception as e:
            logger.error(f"pdfplumber failed: {e}")
            self._raw_text = ""
            self._tables = []

    def extract_metadata(self) -> AccountMetadata:
        """Extract account holder name, account number, and bank name from PDF text."""
        name = extract_account_holder_name(self._raw_text)
        account_no = extract_account_number(self._raw_text)
        bank_name = detect_bank(self._raw_text)
        return AccountMetadata(
            account_holder_name=name,
            account_no=account_no,
            bank_name=bank_name,
        )

    def extract_transactions(self) -> list[ParsedTransaction]:
        """
        Try each extraction strategy in order until one returns rows.
        Strategy 1: pdfplumber tables
        Strategy 2: camelot (lattice/stream)
        Strategy 3: text-line regex fallback
        """
        # Strategy 1: pdfplumber tables
        txns = self._extract_from_plumber_tables()
        if txns:
            logger.info(f"pdfplumber tables: {len(txns)} transactions")
            return txns

        # Strategy 2: camelot
        txns = self._extract_from_camelot()
        if txns:
            logger.info(f"camelot: {len(txns)} transactions")
            return txns

        # Strategy 3: text-line regex fallback
        txns = self._extract_from_text()
        logger.info(f"text regex fallback: {len(txns)} transactions")
        return txns

    def _extract_from_plumber_tables(self) -> list[ParsedTransaction]:
        """Use tables extracted by pdfplumber."""
        all_txns: list[ParsedTransaction] = []

        for table in self._tables:
            if not table or len(table) < 2:
                continue

            # First non-empty row is treated as headers
            headers = [str(cell or "").strip() for cell in table[0]]
            col_map = _map_columns(headers)

            if "date" not in col_map or "description" not in col_map:
                continue  # Not a transaction table

            txns = _parse_table_rows(table[1:], col_map)
            all_txns.extend(txns)

        return all_txns

    def _extract_from_camelot(self) -> list[ParsedTransaction]:
        """
        Attempt camelot table extraction (lattice mode, then stream).
        camelot is better at bordered/ruled tables.
        """
        try:
            import camelot
            all_txns: list[ParsedTransaction] = []

            for flavor in ("lattice", "stream"):
                try:
                    tables = camelot.read_pdf(
                        str(self.file_path),
                        pages="all",
                        flavor=flavor,
                    )
                    for tbl in tables:
                        df = tbl.df
                        if df.empty or len(df) < 2:
                            continue
                        headers = list(df.iloc[0])
                        col_map = _map_columns(headers)
                        if "date" not in col_map:
                            continue
                        rows = df.iloc[1:].values.tolist()
                        txns = _parse_table_rows(rows, col_map)
                        all_txns.extend(txns)

                    if all_txns:
                        return all_txns
                except Exception as e:
                    logger.warning(f"camelot {flavor} failed: {e}")

        except ImportError:
            logger.warning("camelot not available, skipping.")

        return []

    def _extract_from_text(self) -> list[ParsedTransaction]:
        """
        Regex-based fallback: scan lines for date + amount patterns.
        Handles simple text-rendered statements.
        """
        # Common date formats: DD/MM/YYYY, DD-MM-YYYY, DD MMM YYYY
        date_pattern = re.compile(
            r"(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4}|\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{2,4})",
            re.IGNORECASE,
        )
        amount_pattern = re.compile(r"[\d,]+\.\d{2}")

        transactions = []
        for line in self._raw_text.splitlines():
            line = line.strip()
            date_match = date_pattern.search(line)
            amounts = amount_pattern.findall(line)

            if not date_match or not amounts:
                continue

            # Heuristic: last amount is balance, penultimate is debit or credit
            amounts_float = [float(a.replace(",", "")) for a in amounts]
            balance = amounts_float[-1] if len(amounts_float) >= 1 else 0.0
            debit = amounts_float[-2] if len(amounts_float) >= 2 else 0.0
            credit = 0.0

            # Remove date and amounts to get description
            desc = date_pattern.sub("", line)
            desc = amount_pattern.sub("", desc).strip(" |/-")

            if desc:
                transactions.append(ParsedTransaction(
                    date=date_match.group(1),
                    description=desc,
                    debit=debit,
                    credit=credit,
                    balance=balance,
                ))

        return transactions
