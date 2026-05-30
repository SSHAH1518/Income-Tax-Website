"""
ai/metadata_extractor.py
-------------------------
AI fallback for account metadata extraction using Groq.
Called only when regex extraction returns empty account holder name.
Sends only the first 1500 chars of the statement header — never the full file.
"""

import json
import re
import asyncio
from loguru import logger
from groq import Groq

from app.core.config import get_settings

settings = get_settings()
_client: Groq | None = None
MODEL = "llama-3.1-8b-instant"


def _get_client() -> Groq | None:
    global _client
    if _client is None:
        if not settings.groq_api_key:
            return None
        _client = Groq(api_key=settings.groq_api_key)
    return _client


SYSTEM_PROMPT = """Extract account information from an Indian bank statement header.

Return ONLY a JSON object with exactly these three fields:
- account_holder_name: full name of the account holder (empty string if not found)
- account_no: account number, may be masked with X (empty string if not found)
- bank_name: bank name e.g. HDFC, ICICI, SBI, Axis, Kotak (empty string if not found)

Do not guess. Return JSON only — no markdown, no explanation."""


def _extract_sync(header_text: str) -> dict[str, str]:
    empty = {"account_holder_name": "", "account_no": "", "bank_name": ""}
    try:
        client = _get_client()
        if client is None:
            return empty

        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Bank statement header:\n\n{header_text[:1500]}"},
            ],
            temperature=0.0,
            max_tokens=150,
        )
        raw = response.choices[0].message.content or ""
        clean = re.sub(r"```(?:json)?|```", "", raw).strip()
        data = json.loads(clean)

        result = {
            "account_holder_name": str(data.get("account_holder_name", "")).strip(),
            "account_no": str(data.get("account_no", "")).strip(),
            "bank_name": str(data.get("bank_name", "")).strip(),
        }
        logger.info(f"AI metadata result: {result}")
        return result

    except Exception as e:
        logger.warning(f"Groq metadata extraction failed: {e}")
        return empty


async def extract_metadata_with_ai(header_text: str) -> dict[str, str]:
    if not settings.groq_api_key or not header_text.strip():
        return {"account_holder_name": "", "account_no": "", "bank_name": ""}

    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _extract_sync, header_text)
