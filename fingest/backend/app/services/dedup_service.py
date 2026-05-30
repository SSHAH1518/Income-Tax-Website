"""
services/dedup_service.py
--------------------------
SHA256-based document deduplication.
Prevents the same file from being processed twice.
"""

import hashlib
from loguru import logger


def compute_file_hash(content: bytes) -> str:
    """Return SHA256 hex digest of file content."""
    return hashlib.sha256(content).hexdigest()


def compute_string_hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()
