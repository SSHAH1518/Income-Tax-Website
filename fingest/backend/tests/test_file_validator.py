"""
tests/test_file_validator.py
-----------------------------
Tests for file security validation: extension, size, magic bytes, sanitization.
"""

import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.utils.file_validator import (
    validate_extension,
    validate_file_size,
    validate_magic_bytes,
    sanitize_filename,
    validate_upload,
    FileValidationError,
)

# Real magic bytes
PDF_MAGIC = b"%PDF-1.4\n%..."
XLS_MAGIC = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" + b"\x00" * 100
XLSX_MAGIC = b"PK\x03\x04" + b"\x00" * 100


class TestValidateExtension:

    def test_pdf_allowed(self):
        assert validate_extension("statement.pdf") == ".pdf"

    def test_xlsx_allowed(self):
        assert validate_extension("statement.xlsx") == ".xlsx"

    def test_xls_allowed(self):
        assert validate_extension("statement.xls") == ".xls"

    def test_uppercase_extension(self):
        assert validate_extension("STATEMENT.PDF") == ".pdf"

    def test_exe_rejected(self):
        with pytest.raises(FileValidationError, match="Unsupported"):
            validate_extension("malware.exe")

    def test_csv_rejected(self):
        with pytest.raises(FileValidationError):
            validate_extension("data.csv")

    def test_no_extension_rejected(self):
        with pytest.raises(FileValidationError):
            validate_extension("noextension")

    def test_double_extension_uses_last(self):
        # "statement.pdf.exe" — extension is .exe, should be rejected
        with pytest.raises(FileValidationError):
            validate_extension("statement.pdf.exe")


class TestValidateFileSize:

    def test_within_limit(self):
        # Should not raise
        validate_file_size(b"x" * 1000, max_bytes=1024 * 1024)

    def test_exactly_at_limit(self):
        max_bytes = 5 * 1024 * 1024
        validate_file_size(b"x" * max_bytes, max_bytes=max_bytes)

    def test_exceeds_limit(self):
        with pytest.raises(FileValidationError, match="too large"):
            validate_file_size(b"x" * (21 * 1024 * 1024), max_bytes=20 * 1024 * 1024)

    def test_empty_file_allowed(self):
        validate_file_size(b"", max_bytes=1024)


class TestValidateMagicBytes:

    def test_pdf_magic_passes(self):
        validate_magic_bytes(PDF_MAGIC, ".pdf")

    def test_xls_magic_passes(self):
        validate_magic_bytes(XLS_MAGIC, ".xls")

    def test_xlsx_magic_passes(self):
        validate_magic_bytes(XLSX_MAGIC, ".xlsx")

    def test_wrong_magic_for_pdf(self):
        # XLS content but claimed to be PDF
        with pytest.raises(FileValidationError, match="content does not match"):
            validate_magic_bytes(XLS_MAGIC, ".pdf")

    def test_wrong_magic_for_xls(self):
        with pytest.raises(FileValidationError, match="content does not match"):
            validate_magic_bytes(PDF_MAGIC, ".xls")

    def test_wrong_magic_for_xlsx(self):
        with pytest.raises(FileValidationError):
            validate_magic_bytes(XLS_MAGIC, ".xlsx")


class TestSanitizeFilename:

    def test_normal_filename_unchanged(self):
        result = sanitize_filename("statement_jan2024.pdf")
        assert "statement" in result
        assert result.endswith(".pdf")

    def test_spaces_replaced_with_underscores(self):
        result = sanitize_filename("my statement jan 2024.pdf")
        assert " " not in result

    def test_path_traversal_stripped(self):
        result = sanitize_filename("../../etc/passwd")
        assert ".." not in result
        assert "/" not in result

    def test_special_chars_removed(self):
        result = sanitize_filename("stat@#$%ement!.pdf")
        assert "@" not in result
        assert "#" not in result

    def test_long_filename_truncated(self):
        long_name = "a" * 200 + ".pdf"
        result = sanitize_filename(long_name)
        assert len(result) <= 85  # 80 stem + 4 suffix + dot

    def test_extension_preserved(self):
        assert sanitize_filename("file.xlsx").endswith(".xlsx")
        assert sanitize_filename("file.xls").endswith(".xls")
        assert sanitize_filename("file.pdf").endswith(".pdf")


class TestValidateUpload:

    def test_valid_pdf(self):
        content = PDF_MAGIC + b"\x00" * 100
        result = validate_upload("statement.pdf", content, max_bytes=10 * 1024 * 1024)
        assert result.endswith(".pdf")

    def test_valid_xlsx(self):
        content = XLSX_MAGIC + b"\x00" * 100
        result = validate_upload("accounts.xlsx", content, max_bytes=10 * 1024 * 1024)
        assert result.endswith(".xlsx")

    def test_bad_extension_raises(self):
        with pytest.raises(FileValidationError):
            validate_upload("bad.txt", b"content", max_bytes=10 * 1024 * 1024)

    def test_too_large_raises(self):
        with pytest.raises(FileValidationError, match="too large"):
            validate_upload("ok.pdf", PDF_MAGIC + b"x" * 1000, max_bytes=50)

    def test_magic_mismatch_raises(self):
        # XLS content but .pdf extension
        with pytest.raises(FileValidationError):
            validate_upload("fake.pdf", XLS_MAGIC, max_bytes=10 * 1024 * 1024)
