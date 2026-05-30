"""api/v1/router.py — Aggregates all API v1 route modules."""

from fastapi import APIRouter
from app.api.v1 import auth, documents, transactions, analytics, tax, ai_review

router = APIRouter(prefix="/api/v1")

router.include_router(auth.router)
router.include_router(documents.router)
router.include_router(transactions.router)
router.include_router(analytics.router)
router.include_router(tax.router)
router.include_router(ai_review.router)
