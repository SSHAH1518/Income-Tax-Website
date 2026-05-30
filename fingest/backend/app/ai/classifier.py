"""
ai/classifier.py
-----------------
Transaction classification using Groq API (free tier).

Model: llama-3.1-8b-instant
Free tier: 14,400 requests/day, 6,000 tokens/minute.

Classifies up to 20 transactions per API call (batch prompt)
so 729 transactions = ~37 API calls instead of 729.
"""

import json
import re
import asyncio
from loguru import logger
from groq import Groq

from app.core.config import get_settings
from app.schemas.transaction import AIClassification, ParsedTransaction

settings = get_settings()

_client: Groq | None = None

MODEL = "llama-3.1-8b-instant"


def _get_client() -> Groq:
    global _client
    if _client is None:
        if not settings.groq_api_key:
            raise RuntimeError("GROQ_API_KEY is not set in .env")
        _client = Groq(api_key=settings.groq_api_key)
    return _client


SYSTEM_PROMPT = """You are a financial transaction classifier for Indian bank statements.

Classify each transaction into EXACTLY one allowed category.

ALLOWED EVENT_TYPE: Income | Expense | Investment Debit | Investment Credit

ALLOWED EVENT_SUBTYPE:
- Income            -> Salary | Dividend | Interest
- Expense           -> Any Expense
- Investment Debit  -> ICICI Demat | Axis Demat | Mutual Funds | Bonds/FD's
- Investment Credit -> ICICI Demat | Axis Demat | Mutual Funds | Bonds/FD's

ALLOWED EVENT_SUBTYPE_SUBTYPE:
- Only when subtype is "Interest" -> FD's | Bonds
- All other cases -> NA

RULES:
- Return ONLY a valid JSON array. One object per transaction, same order as input.
- No markdown, no explanation, no extra text.
- confidence is a float 0.0 to 1.0.
- If unsure: {"event_type":"Expense","event_subtype":"Any Expense","event_subtype_subtype":"NA","confidence":0.4}

Example output for 2 transactions:
[
  {"event_type":"Income","event_subtype":"Salary","event_subtype_subtype":"NA","confidence":0.97},
  {"event_type":"Expense","event_subtype":"Any Expense","event_subtype_subtype":"NA","confidence":0.85}
]"""


VALID_EVENT_TYPES = {"Income", "Expense", "Investment Debit", "Investment Credit"}
VALID_SUBTYPES = {
    "Salary", "Dividend", "Interest", "Any Expense",
    "ICICI Demat", "Axis Demat", "Mutual Funds", "Bonds/FD's",
}
VALID_SUBTYPE_SUBTYPES = {"FD's", "Bonds", "NA"}

SAFE_DEFAULT = AIClassification(
    event_type="Expense",
    event_subtype="Any Expense",
    event_subtype_subtype="NA",
    confidence=0.1,
)


def _parse_single(data: dict) -> AIClassification:
    event_type = data.get("event_type", "")
    event_subtype = data.get("event_subtype", "")
    event_subtype_subtype = data.get("event_subtype_subtype", "NA")
    try:
        confidence = float(data.get("confidence", 0.0))
    except (ValueError, TypeError):
        confidence = 0.0

    if event_type not in VALID_EVENT_TYPES:
        return SAFE_DEFAULT
    if event_subtype not in VALID_SUBTYPES:
        return SAFE_DEFAULT
    if event_subtype_subtype not in VALID_SUBTYPE_SUBTYPES:
        event_subtype_subtype = "NA"

    return AIClassification(
        event_type=event_type,
        event_subtype=event_subtype,
        event_subtype_subtype=event_subtype_subtype,
        confidence=confidence,
    )


def _parse_batch_response(raw: str, expected_count: int) -> list[AIClassification]:
    try:
        clean = re.sub(r"```(?:json)?|```", "", raw).strip()
        data = json.loads(clean)

        if not isinstance(data, list):
            logger.warning(f"Non-list response: {raw[:200]}")
            return [SAFE_DEFAULT] * expected_count

        results = [_parse_single(item) for item in data[:expected_count]]
        while len(results) < expected_count:
            results.append(SAFE_DEFAULT)
        return results

    except Exception as e:
        logger.warning(f"Parse error: {e} | Raw: {raw[:300]}")
        return [SAFE_DEFAULT] * expected_count


def _classify_batch_sync(
    transactions: list[ParsedTransaction],
    batch_index: int,
) -> list[AIClassification]:
    """Synchronous Groq call — run in executor to avoid blocking event loop."""
    if not transactions:
        return []

    txn_lines = []
    for i, txn in enumerate(transactions, 1):
        amount = txn.credit if txn.credit > 0 else txn.debit
        direction = "CREDIT" if txn.credit > 0 else "DEBIT"
        txn_lines.append(
            f'{i}. "{txn.description}" | {direction} Rs.{amount:,.2f}'
        )

    user_prompt = (
        f"Classify these {len(transactions)} transactions. "
        f"Return a JSON array with {len(transactions)} objects:\n\n"
        + "\n".join(txn_lines)
    )

    try:
        client = _get_client()
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.0,
            max_tokens=4096,
        )
        raw = response.choices[0].message.content or ""
        results = _parse_batch_response(raw, len(transactions))
        logger.info(f"Batch {batch_index}: {len(transactions)} transactions classified")
        return results

    except Exception as e:
        logger.error(f"Groq batch {batch_index} error: {e}")
        return [SAFE_DEFAULT] * len(transactions)


async def classify_transaction(txn: ParsedTransaction) -> AIClassification:
    """Classify a single transaction."""
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(
        None, _classify_batch_sync, [txn], 0
    )
    return results[0]


async def classify_transactions_batch(
    transactions: list[ParsedTransaction],
    batch_size: int = 20,
) -> list[AIClassification]:
    """
    Classify all transactions in batches of 20.
    Groq free tier: 6,000 tokens/min — sequential with 0.5s gap.
    729 transactions = 37 batches ≈ 20-30 seconds total.
    """
    if not transactions:
        return []

    if not settings.groq_api_key:
        logger.warning("No GROQ_API_KEY set — using safe defaults.")
        return [SAFE_DEFAULT] * len(transactions)

    batches = [
        transactions[i: i + batch_size]
        for i in range(0, len(transactions), batch_size)
    ]
    total = len(batches)
    logger.info(
        f"Classifying {len(transactions)} transactions "
        f"in {total} batches of {batch_size}"
    )

    loop = asyncio.get_event_loop()
    all_results: list[AIClassification] = []

    for i, batch in enumerate(batches, 1):
        results = await loop.run_in_executor(
            None, _classify_batch_sync, batch, i
        )
        all_results.extend(results)
        if i < total:
            await asyncio.sleep(0.5)

    return all_results
