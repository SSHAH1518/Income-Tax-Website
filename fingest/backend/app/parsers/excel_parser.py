"""
parsers/excel_parser.py
------------------------
Extracts transactions and metadata from XLS/XLSX bank statements.

Handles the wide variety of Indian bank statement formats:
- ICICI Bank XLS (metadata in merged cells above the table, 
  "Transaction Date", "Value Date" headers, Dr/Cr in single column)
- HDFC Bank XLSX (standard debit/credit columns)
- SBI XLS (narration instead of description)
- Axis / Kotak / generic formats

Strategy:
1. Scan first 40 rows to find the header row (most flexible heuristic)
2. Collect all text above the header as metadata
3. Map column names flexibly using expanded keyword sets
4. Handle combined Dr/Cr amount columns (single "Amount" col with +/-)
5. Handle "Withdrawal" / "Deposit" column naming (SBI style)
"""

import re
from pathlib import Path
from typing import Optional

import pandas as pd
from loguru import logger

from app.parsers.base_parser import BaseParser
from app.parsers.bank_detector import detect_bank
from app.parsers.metadata_extractor import (
    extract_account_holder_name,
    extract_account_number,
)
from app.schemas import ParsedTransaction, AccountMetadata


# ─────────────────────────────────────────────────────────────
# Expanded keyword sets — covers ICICI, HDFC, SBI, Axis, Kotak
# ─────────────────────────────────────────────────────────────

DATE_KW = {
    "date", "txn date", "transaction date", "value date",
    "posting date", "tran date", "trans date", "valuedate",
    "transaction\ndate", "tran\ndate",
}
DESC_KW = {
    "description", "narration", "particulars", "remarks",
    "details", "transaction details", "trans details",
    "transaction description", "tran particulars",
    "transaction remarks", "cheque details",
}
DEBIT_KW = {
    "debit", "dr", "withdrawal", "withdrawals", "debit amount",
    "debit(dr)", "withdrawal amt", "dr amount", "debit amt",
    "withdrawal amount",
}
CREDIT_KW = {
    "credit", "cr", "deposit", "deposits", "credit amount",
    "credit(cr)", "deposit amt", "cr amount", "credit amt",
    "deposit amount",
}
BALANCE_KW = {
    "balance", "closing balance", "running balance",
    "available balance", "bal", "closing bal",
}
AMOUNT_KW = {
    "amount", "transaction amount", "txn amount", "tran amount",
}


def _normalize_amount(val) -> float:
    """Parse a cell value to float; strips commas, currency symbols."""
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val) if not pd.isna(val) else 0.0
    try:
        cleaned = re.sub(r"[^\d.\-]", "", str(val).replace(",", ""))
        return float(cleaned) if cleaned not in ("", "-") else 0.0
    except (ValueError, TypeError):
        return 0.0


def _cell_matches(cell_str: str, keyword_set: set) -> bool:
    """Case-insensitive check if a cell value is in the keyword set."""
    return cell_str.lower().strip() in keyword_set


def _find_header_row(raw: pd.DataFrame) -> Optional[int]:
    """
    Scan the first 40 rows to find which row is the column header.

    Heuristic: a header row contains at least ONE date-like keyword
    AND at least ONE description-like keyword. We also accept a row
    that has ANY 3+ known financial keywords (for unusual layouts).
    """
    all_kw = DATE_KW | DESC_KW | DEBIT_KW | CREDIT_KW | BALANCE_KW | AMOUNT_KW

    for i in range(min(40, len(raw))):
        row_vals = [str(v).lower().strip() for v in raw.iloc[i].values]

        has_date = any(v in DATE_KW for v in row_vals)
        has_desc = any(v in DESC_KW for v in row_vals)
        has_amount = any(v in DEBIT_KW | CREDIT_KW | AMOUNT_KW for v in row_vals)
        kw_count = sum(1 for v in row_vals if v in all_kw)

        # Primary: date + description (most reliable)
        if has_date and has_desc:
            return i
        # Secondary: date + any amount column
        if has_date and has_amount:
            return i
        # Tertiary: 3+ financial keywords on one row
        if kw_count >= 3:
            return i

    return None


def _extract_dr_cr_from_amount(
    df: pd.DataFrame,
    amount_col: str,
    dr_cr_col: Optional[str] = None,
) -> tuple[list[float], list[float]]:
    """
    Handle the ICICI-style single "Amount" column where the sign (+/-)
    or a separate "Dr/Cr" indicator column tells direction.

    Returns (debits, credits) as float lists.
    """
    debits, credits = [], []

    for idx, row in df.iterrows():
        amt = _normalize_amount(row.get(amount_col))

        if dr_cr_col and dr_cr_col in df.columns:
            indicator = str(row.get(dr_cr_col, "")).strip().lower()
            if indicator in {"dr", "debit", "d", "withdrawal", "w"}:
                debits.append(abs(amt))
                credits.append(0.0)
            elif indicator in {"cr", "credit", "c", "deposit", "dep"}:
                debits.append(0.0)
                credits.append(abs(amt))
            else:
                # Fallback: negative = debit, positive = credit
                if amt < 0:
                    debits.append(abs(amt))
                    credits.append(0.0)
                else:
                    debits.append(0.0)
                    credits.append(abs(amt))
        else:
            # No indicator column — use sign
            if amt < 0:
                debits.append(abs(amt))
                credits.append(0.0)
            else:
                debits.append(0.0)
                credits.append(abs(amt))

    return debits, credits


class ExcelParser(BaseParser):
    """
    Parses XLS/XLSX bank statements with flexible column detection.
    Handles ICICI, HDFC, SBI, Axis, Kotak, and generic formats.
    """

    def __init__(self, file_path: Path):
        super().__init__(file_path)
        self._df: Optional[pd.DataFrame] = None
        self._header_row: Optional[int] = None
        self._raw_text: str = ""
        self._load()

    def _load(self) -> None:
        suffix = self.file_path.suffix.lower()
        engine = "openpyxl" if suffix == ".xlsx" else "xlrd"

        try:
            # Load without header first to scan structure
            raw = pd.read_excel(self.file_path, header=None, engine=engine)
            logger.info(
                f"Excel raw load: {raw.shape[0]} rows x {raw.shape[1]} cols "
                f"(engine={engine})"
            )

            self._header_row = _find_header_row(raw)

            if self._header_row is not None:
                logger.info(f"Header row detected at row index {self._header_row}")

                # Collect metadata from rows above the header
                meta_rows = raw.iloc[: self._header_row]
                self._raw_text = " ".join(
                    str(v)
                    for v in meta_rows.values.flatten()
                    if pd.notna(v) and str(v).strip() not in ("", "nan")
                )

                # Load again with the correct header
                self._df = pd.read_excel(
                    self.file_path,
                    header=self._header_row,
                    engine=engine,
                )

                # Clean column names: strip whitespace and newlines
                self._df.columns = [
                    re.sub(r"\s+", " ", str(c)).strip()
                    for c in self._df.columns
                ]
                logger.info(f"Columns found: {list(self._df.columns)}")

            else:
                logger.warning(
                    "Could not detect header row in first 40 rows. "
                    "Falling back to row 0 as header."
                )
                self._df = pd.read_excel(self.file_path, header=0, engine=engine)
                self._df.columns = [
                    re.sub(r"\s+", " ", str(c)).strip()
                    for c in self._df.columns
                ]
                self._raw_text = ""

        except Exception as e:
            logger.error(f"Excel load failed: {e}")
            self._df = None

    def extract_metadata(self) -> AccountMetadata:
        name = extract_account_holder_name(self._raw_text)
        acct = extract_account_number(self._raw_text)
        bank = detect_bank(self._raw_text)
        return AccountMetadata(
            account_holder_name=name,
            account_no=acct,
            bank_name=bank,
        )

    def extract_transactions(self) -> list[ParsedTransaction]:
        if self._df is None or self._df.empty:
            logger.warning("No data loaded from Excel file.")
            return []

        cols = list(self._df.columns)
        col_lower = {str(c).lower().strip(): c for c in cols}

        # ── Map columns ─────────────────────────────────────
        col_map: dict[str, str] = {}

        for raw_col, original_col in col_lower.items():
            if raw_col in DATE_KW and "date" not in col_map:
                col_map["date"] = original_col
            elif raw_col in DESC_KW and "description" not in col_map:
                col_map["description"] = original_col
            elif raw_col in DEBIT_KW and "debit" not in col_map:
                col_map["debit"] = original_col
            elif raw_col in CREDIT_KW and "credit" not in col_map:
                col_map["credit"] = original_col
            elif raw_col in BALANCE_KW and "balance" not in col_map:
                col_map["balance"] = original_col
            elif raw_col in AMOUNT_KW and "amount" not in col_map:
                col_map["amount"] = original_col

        # Look for a Dr/Cr indicator column
        dr_cr_col: Optional[str] = None
        for raw_col, original_col in col_lower.items():
            if raw_col in {"dr/cr", "cr/dr", "type", "txn type",
                           "transaction type", "debit/credit"}:
                dr_cr_col = original_col
                break

        logger.info(f"Column mapping: {col_map}, dr_cr_col={dr_cr_col}")

        if "date" not in col_map:
            logger.warning(
                f"No date column found. Available columns: {cols}\n"
                f"Raw text snippet: {self._raw_text[:300]}"
            )
            return []

        if "description" not in col_map:
            # Try to use any remaining unmapped text column as description
            mapped_vals = set(col_map.values())
            for c in cols:
                if c not in mapped_vals:
                    sample = self._df[c].dropna().astype(str).head(5)
                    avg_len = sample.str.len().mean()
                    if avg_len > 10:  # Looks like a text description
                        col_map["description"] = c
                        logger.info(f"Using '{c}' as description (avg len={avg_len:.0f})")
                        break

        if "description" not in col_map:
            logger.warning("No description column found.")
            return []

        # ── Determine debit/credit source ─────────────────────
        use_single_amount = (
            "amount" in col_map
            and "debit" not in col_map
            and "credit" not in col_map
        )

        if use_single_amount:
            logger.info(
                f"Using single amount column '{col_map['amount']}' "
                f"with dr_cr indicator '{dr_cr_col}'"
            )
            debits, credits = _extract_dr_cr_from_amount(
                self._df, col_map["amount"], dr_cr_col
            )
        else:
            debits = None
            credits = None

        # ── Parse rows ─────────────────────────────────────────
        transactions: list[ParsedTransaction] = []

        for idx, (_, row) in enumerate(self._df.iterrows()):
            try:
                date_val = str(row.get(col_map["date"], "")).strip()
                desc_val = str(row.get(col_map["description"], "")).strip()

                # Skip empty, NaN, or header-repeat rows
                if date_val.lower() in {"nan", "none", "", "date",
                                        "transaction date", "txn date"}:
                    continue
                if desc_val.lower() in {"nan", "none", ""}:
                    continue

                if use_single_amount:
                    debit_val = debits[idx] if idx < len(debits) else 0.0
                    credit_val = credits[idx] if idx < len(credits) else 0.0
                else:
                    debit_val = _normalize_amount(row.get(col_map.get("debit")))
                    credit_val = _normalize_amount(row.get(col_map.get("credit")))

                balance_val = _normalize_amount(
                    row.get(col_map.get("balance")) if "balance" in col_map else None
                )

                transactions.append(ParsedTransaction(
                    date=date_val,
                    description=desc_val,
                    debit=debit_val,
                    credit=credit_val,
                    balance=balance_val,
                ))

            except Exception as e:
                logger.warning(f"Skipping row {idx}: {e}")
                continue

        logger.info(f"Extracted {len(transactions)} transactions from Excel")
        return transactions
