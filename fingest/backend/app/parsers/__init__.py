"""
parsers/__init__.py
--------------------
Parser factory — returns the correct parser instance based on file extension.
"""

from pathlib import Path
from app.parsers.base_parser import BaseParser
from app.parsers.pdf_parser import PDFParser
from app.parsers.excel_parser import ExcelParser


def get_parser(file_path: Path) -> BaseParser:
    """
    Factory function: return the appropriate parser for the given file.
    Raises ValueError for unsupported types.
    """
    suffix = file_path.suffix.lower()
    if suffix == ".pdf":
        return PDFParser(file_path)
    elif suffix in {".xls", ".xlsx"}:
        return ExcelParser(file_path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")


__all__ = ["get_parser", "BaseParser", "PDFParser", "ExcelParser"]
