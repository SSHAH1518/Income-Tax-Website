"""
utils/file_validator.py
------------------------
Security-focused file validation utilities used by the upload service.

Validates:
- File extension (whitelist)
- File size limits
- Magic bytes / file signatures (true type detection)
- Filename sanitization

Magic byte detection protects against MIME spoofing — a user renaming
a .exe to .pdf won't bypass validation.
"""

from pathlib import Path
from loguru import logger


# ─────────────────────────────────────────────
# Whitelists
# ─────────────────────────────────────────────

ALLOWED_EXTENSIONS = {".pdf", ".xls", ".xlsx"}

# Magic byte signatures: (offset, bytes_to_match, label)
FILE_SIGNATURES: list[tuple[int, bytes, str]] = [
    # PDF: %PDF
    (0, b"%PDF", "pdf"),
    # XLS: old BIFF format (Compound Document)
    (0, b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1", "xls"),
    # XLSX / DOCX: ZIP (Office Open XML)
    (0, b"PK\x03\x04", "xlsx"),
]

# Extension to expected magic labels
EXTENSION_TO_MAGIC: dict[str, set[str]] = {
    ".pdf": {"pdf"},
    ".xls": {"xls"},
    ".xlsx": {"xlsx"},
}


# ─────────────────────────────────────────────
# Validators
# ─────────────────────────────────────────────

class FileValidationError(ValueError):
    """Raised when a file fails validation. Message is user-safe."""
    pass


def validate_extension(filename: str) -> str:
    """
    Check the file extension against the whitelist.
    Returns the lowercase extension on success.
    Raises FileValidationError on failure.
    """
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported file type '{suffix}'. "
            f"Accepted formats: PDF, XLS, XLSX."
        )
    return suffix


def validate_magic_bytes(content: bytes, extension: str) -> None:
    """
    Verify the file content starts with the correct magic bytes for its
    declared extension. Prevents MIME-type spoofing.

    Raises FileValidationError if the magic bytes don't match.
    """
    expected_labels = EXTENSION_TO_MAGIC.get(extension, set())
    if not expected_labels:
        # No magic check defined for this extension — skip
        return

    detected_labels: set[str] = set()
    for offset, signature, label in FILE_SIGNATURES:
        if content[offset : offset + len(signature)] == signature:
            detected_labels.add(label)

    # Check intersection
    if not (detected_labels & expected_labels):
        logger.warning(
            f"Magic byte mismatch: extension={extension}, "
            f"expected={expected_labels}, detected={detected_labels}"
        )
        raise FileValidationError(
            f"File content does not match declared type '{extension}'. "
            f"Please upload a valid {extension.upper().lstrip('.')} file."
        )


def validate_file_size(content: bytes, max_bytes: int) -> None:
    """
    Verify the file is within the size limit.
    Raises FileValidationError if too large.
    """
    if len(content) > max_bytes:
        max_mb = max_bytes // (1024 * 1024)
        raise FileValidationError(
            f"File too large ({len(content) // (1024*1024)}MB). "
            f"Maximum allowed size is {max_mb}MB."
        )


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename: remove path separators and non-ASCII chars,
    collapse spaces, limit length.
    Returns a safe filename string.
    """
    # Strip directory traversal attempts
    name = Path(filename).name
    # Remove anything that's not alphanumeric, dash, underscore, dot, space
    safe = "".join(c for c in name if c.isalnum() or c in "-_. ")
    safe = safe.strip().replace(" ", "_")
    # Limit total length
    stem = Path(safe).stem[:80]
    suffix = Path(safe).suffix
    return f"{stem}{suffix}" if stem else "upload"


def validate_upload(
    filename: str,
    content: bytes,
    max_bytes: int,
) -> str:
    """
    Run all validations in order. Returns the sanitized filename on success.
    Raises FileValidationError with a user-safe message on any failure.
    """
    extension = validate_extension(filename)
    validate_file_size(content, max_bytes)
    validate_magic_bytes(content, extension)
    safe_name = sanitize_filename(filename)
    logger.debug(f"File validation passed: {safe_name} ({len(content)} bytes)")
    return safe_name
