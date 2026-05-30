"""
parsers/base_parser.py
-----------------------
Abstract base class all parsers must implement.
Enforces a consistent output contract regardless of file type or bank format.

The AI metadata fallback is invoked here at the base level so all concrete
parsers automatically get it without duplicating the logic.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from loguru import logger

from app.schemas import ParsedTransaction, AccountMetadata


class BaseParser(ABC):
    """
    Every concrete parser (PDF, Excel) must inherit from this.
    Contract: given a file path, return structured metadata + transactions.
    """

    def __init__(self, file_path: Path):
        self.file_path = file_path

    @abstractmethod
    def extract_metadata(self) -> AccountMetadata:
        """
        Extract account holder name, account number, and bank name
        from the statement header / summary sections using regex.
        """
        ...

    @abstractmethod
    def extract_transactions(self) -> list[ParsedTransaction]:
        """
        Extract all transaction rows in the standardized ParsedTransaction format.
        """
        ...

    def parse(self) -> tuple[AccountMetadata, list[ParsedTransaction]]:
        """
        Orchestration method — run metadata + transaction extraction.
        Metadata extraction is synchronous (regex-first, AI fallback is
        triggered separately by the upload service if needed).
        """
        metadata = self.extract_metadata()
        transactions = self.extract_transactions()

        if not metadata.account_holder_name:
            logger.warning(
                "Regex metadata extraction returned empty name. "
                "AI fallback will be triggered by the upload service."
            )

        return metadata, transactions
