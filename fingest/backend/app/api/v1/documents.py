"""api/v1/documents.py — Document upload and management endpoints."""

from fastapi import APIRouter, File, UploadFile, Depends, Query, HTTPException
from loguru import logger

from app.core.dependencies import get_current_user, CurrentUser
from app.db.client import get_db
from app.repositories.document_repository import DocumentRepository
from app.services.document_service import DocumentService
from app.schemas.document import DocumentResponse, UploadInitResponse, JobStatusResponse
from app.schemas.common import ResponseEnvelope, PaginatedResponse

router = APIRouter(prefix="/documents", tags=["Documents"])


def _get_doc_service(db=Depends(get_db)) -> DocumentService:
    return DocumentService(DocumentRepository(db))


@router.post("/upload", response_model=ResponseEnvelope[dict])
async def upload_document(
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(get_current_user),
    svc: DocumentService = Depends(_get_doc_service),
):
    """
    Upload a bank statement.
    Processing runs inline — the response is returned after full processing.
    For large statements (500+ transactions) this may take 30-60 seconds.
    """
    doc = await svc.handle_upload(
        file=file,
        user_id=current_user.user_id,
        uploaded_by=current_user.user_id,
    )
    return ResponseEnvelope(
        data={
            "document_id": str(doc.id),
            "status": doc.status.value if doc.status else "completed",
            "transaction_count": doc.transaction_count,
            "bank_name": doc.bank_name,
            "account_holder_name": doc.account_holder_name,
            "account_no": doc.account_no,
        },
        message=f"Statement processed successfully. {doc.transaction_count} transactions stored.",
    )


@router.get("", response_model=ResponseEnvelope[dict])
async def list_documents(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    repo = DocumentRepository(db)
    skip = (page - 1) * page_size
    docs = await repo.find_by_user(current_user.user_id, skip=skip, limit=page_size)
    total = await repo.count_by_user(current_user.user_id)

    items = [
        {
            "id": str(d.id),
            "file_name": d.file_name,
            "file_size_bytes": d.file_size_bytes,
            "bank_name": d.bank_name,
            "account_no": d.account_no,
            "account_holder_name": d.account_holder_name,
            "status": d.status.value if d.status else "",
            "transaction_count": d.transaction_count,
            "tags": d.tags,
            "created_at": d.created_at.isoformat() if d.created_at else "",
            "processed_at": d.processed_at.isoformat() if d.processed_at else None,
        }
        for d in docs
    ]
    return ResponseEnvelope(data={
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size,
    })


@router.get("/{document_id}/status", response_model=ResponseEnvelope[dict])
async def get_document_status(
    document_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.find_by_id(document_id)

    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Document not found.")

    return ResponseEnvelope(data={
        "document_id": document_id,
        "status": doc.status.value if doc.status else "",
        "transaction_count": doc.transaction_count,
        "current_step": f"{doc.transaction_count} transactions processed" if doc.transaction_count else "Processing...",
        "created_at": doc.created_at.isoformat() if doc.created_at else "",
        "updated_at": doc.processed_at.isoformat() if doc.processed_at else "",
    })


@router.delete("/{document_id}", response_model=ResponseEnvelope[dict])
async def delete_document(
    document_id: str,
    current_user: CurrentUser = Depends(get_current_user),
    db=Depends(get_db),
):
    doc_repo = DocumentRepository(db)
    doc = await doc_repo.find_by_id(document_id)

    if not doc or doc.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Document not found.")

    await doc_repo.delete_by_id(document_id)
    return ResponseEnvelope(data={}, message="Document deleted.")
