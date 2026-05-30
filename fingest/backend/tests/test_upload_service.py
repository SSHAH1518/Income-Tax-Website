"""
tests/test_upload_service.py
------------------------------
Integration tests for the UploadService orchestration pipeline.
All external dependencies (MongoDB, OpenAI, parsers, bson) are mocked.
"""

import pytest
import sys
import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).parent.parent))

# ── Pre-mock bson (not installed in sandbox) ────────────────────────────────
bson_mock = MagicMock()
bson_mock.ObjectId = MagicMock
sys.modules.setdefault("bson", bson_mock)


# ── Shared test data ─────────────────────────────────────────────────────────
PDF_MAGIC = b"%PDF-1.4\n" + b"\x00" * 200
XLSX_MAGIC = b"PK\x03\x04" + b"\x00" * 200

FAKE_META = {"account_holder_name": "Somin Shah", "account_no": "XXXX1234", "bank_name": "HDFC"}
EMPTY_META = {"account_holder_name": "", "account_no": "", "bank_name": ""}

FAKE_TRANSACTIONS = [
    {"date": "2024-01-01", "description": "SALARY INFOSYS", "debit": 0, "credit": 85000.0, "balance": 95000.0},
    {"date": "2024-01-05", "description": "ATM WITHDRAWAL", "debit": 5000.0, "credit": 0, "balance": 90000.0},
]


def make_upload_file(filename: str, content: bytes):
    mock = MagicMock()
    mock.filename = filename
    mock.content_type = "application/pdf"
    mock.read = AsyncMock(return_value=content)
    return mock


def make_repo(raw_count=2, norm_count=2):
    repo = MagicMock()
    repo.insert_raw_transactions = AsyncMock(return_value=raw_count)
    repo.insert_normalized_transactions = AsyncMock(return_value=norm_count)
    return repo


def make_parser(meta_dict, txn_dicts):
    from app.schemas import ParsedTransaction, AccountMetadata
    metadata = AccountMetadata(**meta_dict)
    transactions = [ParsedTransaction(**t) for t in txn_dicts]
    mock = MagicMock()
    mock.parse.return_value = (metadata, transactions)
    mock._raw_text = "HDFC Bank\nAccount Holder Name : Somin Shah"
    return mock


def make_classifications(n=2):
    from app.schemas import AIClassification
    types = ["Income", "Expense"]
    subs = ["Salary", "Any Expense"]
    return [
        AIClassification(
            event_type=types[i % 2],
            event_subtype=subs[i % 2],
            event_subtype_subtype="NA",
            confidence=0.9,
        )
        for i in range(n)
    ]


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


# ── Validation tests ─────────────────────────────────────────────────────────

class TestUploadServiceValidation:

    def test_bad_extension_raises_400(self):
        from app.services.upload_service import UploadService
        from fastapi import HTTPException

        service = UploadService(make_repo())
        file = make_upload_file("malware.exe", b"content")

        with pytest.raises(HTTPException) as exc:
            run(service.process_upload(file))
        assert exc.value.status_code == 400

    def test_file_too_large_raises_400(self):
        from app.services.upload_service import UploadService
        from fastapi import HTTPException

        service = UploadService(make_repo())
        huge = PDF_MAGIC + b"x" * (25 * 1024 * 1024)  # 25MB > 20MB limit
        file = make_upload_file("big.pdf", huge)

        with pytest.raises(HTTPException) as exc:
            run(service.process_upload(file))
        assert exc.value.status_code == 400

    def test_magic_mismatch_raises_400(self):
        from app.services.upload_service import UploadService
        from fastapi import HTTPException

        xls_magic = b"\xD0\xCF\x11\xE0\xA1\xB1\x1A\xE1" + b"\x00" * 200
        service = UploadService(make_repo())
        file = make_upload_file("fake.pdf", xls_magic)  # wrong magic for .pdf

        with pytest.raises(HTTPException) as exc:
            run(service.process_upload(file))
        assert exc.value.status_code == 400


# ── Pipeline tests ────────────────────────────────────────────────────────────

class TestUploadServicePipeline:

    def _patch_all(self, meta, transactions, classifications, ai_meta=None):
        """Return a context that patches parser, classify, save, and AI meta."""
        from unittest.mock import patch as _patch
        saved = MagicMock(spec=Path)
        saved.name = "20240101_statement.pdf"
        saved.suffix = ".pdf"

        patches = [
            _patch("app.services.upload_service.get_parser", return_value=make_parser(meta, transactions)),
            _patch("app.services.upload_service.classify_transactions_batch", new=AsyncMock(return_value=classifications)),
            _patch("app.services.upload_service.UploadService._save_file", return_value=saved),
            _patch("app.services.upload_service.extract_metadata_with_ai", new=AsyncMock(
                return_value=ai_meta or {"account_holder_name": "", "account_no": "", "bank_name": ""}
            )),
        ]
        return patches

    def _run_with_patches(self, patches, file, repo):
        from app.services.upload_service import UploadService
        ctx_managers = [p.start() for p in patches]
        try:
            service = UploadService(repo)
            result = run(service.process_upload(file))
            return result
        finally:
            for p in patches:
                p.stop()

    def test_successful_upload_returns_correct_response(self):
        patches = self._patch_all(FAKE_META, FAKE_TRANSACTIONS, make_classifications(2))
        result = self._run_with_patches(patches, make_upload_file("stmt.pdf", PDF_MAGIC), make_repo(2, 2))

        assert result.success is True
        assert result.total_transactions == 2
        assert result.stored_raw == 2
        assert result.stored_normalized == 2
        assert result.account_metadata.account_holder_name == "Somin Shah"
        assert result.account_metadata.bank_name == "HDFC"
        assert len(result.preview) == 2

    def test_empty_transactions_raises_422(self):
        from fastapi import HTTPException
        patches = self._patch_all(FAKE_META, [], [])
        file = make_upload_file("empty.pdf", PDF_MAGIC)

        with pytest.raises(HTTPException) as exc:
            self._run_with_patches(patches, file, make_repo())
        assert exc.value.status_code == 422

    def test_ai_metadata_fallback_triggered_when_name_missing(self):
        ai_meta = {"account_holder_name": "AI Name", "account_no": "AI123", "bank_name": "SBI"}
        patches = self._patch_all(EMPTY_META, FAKE_TRANSACTIONS, make_classifications(2), ai_meta=ai_meta)
        result = self._run_with_patches(patches, make_upload_file("stmt.pdf", PDF_MAGIC), make_repo())

        # AI fallback should have filled in the name
        assert result.account_metadata.account_holder_name == "AI Name"
        assert result.account_metadata.bank_name == "SBI"

    def test_preview_capped_at_50_rows(self):
        big_txns = [
            {"date": f"2024-01-{(i%28)+1:02d}", "description": f"TXN {i}",
             "debit": 100.0, "credit": 0.0, "balance": 10000.0}
            for i in range(100)
        ]
        patches = self._patch_all(FAKE_META, big_txns, make_classifications(100))
        result = self._run_with_patches(patches, make_upload_file("big.pdf", PDF_MAGIC), make_repo(100, 100))

        assert result.total_transactions == 100
        assert len(result.preview) == 50

    def test_preview_has_correct_account_holder_on_every_row(self):
        patches = self._patch_all(FAKE_META, FAKE_TRANSACTIONS, make_classifications(2))
        result = self._run_with_patches(patches, make_upload_file("stmt.pdf", PDF_MAGIC), make_repo())

        for row in result.preview:
            assert row.account_holder_name == "Somin Shah"

    def test_db_insert_called_with_correct_counts(self):
        repo = make_repo()
        patches = self._patch_all(FAKE_META, FAKE_TRANSACTIONS, make_classifications(2))
        self._run_with_patches(patches, make_upload_file("stmt.pdf", PDF_MAGIC), repo)

        # Both insert methods should have been called once with 2-item lists
        repo.insert_raw_transactions.assert_called_once()
        repo.insert_normalized_transactions.assert_called_once()
        raw_arg = repo.insert_raw_transactions.call_args[0][0]
        norm_arg = repo.insert_normalized_transactions.call_args[0][0]
        assert len(raw_arg) == 2
        assert len(norm_arg) == 2
