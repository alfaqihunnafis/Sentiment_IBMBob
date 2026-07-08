"""
services/llm_service.py
-----------------------
PRD § 4 + § 5 – LLM Orchestration & Prompt Layering.

This module is the central orchestrator that:
  1. Builds the 4-layer system prompt (PRD § 4).
  2. Wraps the sanitised user input in XML boundary tags to isolate it
     from the instruction plane (PRD § 5.1 point 1 – Prompt Injection
     Mitigation).
  3. Calls the IBM Bob API (mock implementation for PoC; replace
     `_call_ibm_bob_mock` with the real HTTP client in production).
  4. Returns the raw string so the validation layer can act on it.

NFR Target:
  The IBM Bob API call is async to avoid blocking the FastAPI event loop.
  With a real integration, total p95 latency should stay under 2.5 s
  (PRD § 6 – Performance / Latency).
"""

import asyncio
import json
import logging
import time
from typing import Any

from app.prompts.system_prompt import build_system_prompt

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# XML boundary tag constants  (PRD § 5.1 point 1)
# Used to isolate user content from the instruction plane, preventing
# prompt injection attacks.
# ---------------------------------------------------------------------------
_USER_TAG_OPEN = "<user_review>"
_USER_TAG_CLOSE = "</user_review>"


def _wrap_user_input(text: str) -> str:
    """Wrap sanitised user text in boundary tags (PRD § 5.1 point 1)."""
    return f"{_USER_TAG_OPEN} {text} {_USER_TAG_CLOSE}"


# ---------------------------------------------------------------------------
# IBM Bob API – mock placeholder
# ---------------------------------------------------------------------------
# In production, replace this function with an actual HTTP call to the
# IBM Bob endpoint, e.g. using `httpx.AsyncClient`.
#
# Expected contract:
#   Input  – system_prompt (str), user_message (str)
#   Output – raw response string (should be a valid JSON object per Layer 4)
# ---------------------------------------------------------------------------

async def _call_ibm_bob_mock(system_prompt: str, user_message: str) -> str:
    """
    Placeholder IBM Bob API client.

    Simulates a ~200 ms network call and returns a hard-coded JSON string
    that mirrors the schema defined in PRD § 3 / § 4.

    Replace with::

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                settings.IBM_BOB_API_URL,
                json={
                    "system": system_prompt,
                    "user": user_message,
                    "temperature": 0.0,   # deterministic output
                },
                headers={"Authorization": f"Bearer {settings.IBM_BOB_API_KEY}"},
                timeout=5.0,
            )
            resp.raise_for_status()
            return resp.json()["output"]
    """
    # Simulate network latency (remove in production)
    await asyncio.sleep(0.2)

    logger.debug("IBM Bob mock called. System prompt length: %d chars", len(system_prompt))

    # Deterministic mock response – models positive feedback
    mock_payload: dict[str, Any] = {
        "sentimen": "POSITIF",
        "urgensi": "RENDAH",
        "aspek": ["UI/UX", "Kecepatan"],
        "analisis_sarkasme": False,
    }
    return json.dumps(mock_payload, ensure_ascii=False)


# ---------------------------------------------------------------------------
# Public orchestration function
# ---------------------------------------------------------------------------

async def analyze_with_llm(clean_text: str) -> str:
    """
    Orchestrate the full LLM call pipeline for a single feedback item.

    Steps
    -----
    1. Build the assembled 4-layer system prompt.
    2. Wrap *clean_text* in XML boundary tags.
    3. Dispatch to IBM Bob API (mock or real).
    4. Return the raw response string for downstream JSON validation.

    Parameters
    ----------
    clean_text:
        PII-scrubbed feedback text.

    Returns
    -------
    str
        Raw string response from the LLM; may be valid JSON or malformed
        (handled by :mod:`app.utils.json_validator`).
    """
    t0 = time.monotonic()

    system_prompt = build_system_prompt()
    user_message = _wrap_user_input(clean_text)

    raw_response = await _call_ibm_bob_mock(system_prompt, user_message)

    elapsed_ms = (time.monotonic() - t0) * 1000
    logger.info("IBM Bob responded in %.1f ms", elapsed_ms)

    # NFR § 6 – warn if we are approaching the 2 500 ms SLA ceiling
    if elapsed_ms > 2000:
        logger.warning(
            "LLM call latency %.1f ms is approaching the 2 500 ms NFR ceiling.",
            elapsed_ms,
        )

    return raw_response
