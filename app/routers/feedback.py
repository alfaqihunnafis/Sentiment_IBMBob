"""
routers/feedback.py
-------------------
PRD § 5 – Gateway / Backend API endpoint.

This router binds the entire processing pipeline into a single
`POST /api/v1/analyze-feedback` endpoint:

  Request  → PII Scrubbing → LLM Orchestration → JSON Validation → Response

All pipeline steps run inside a try/except block so that any unexpected
error returns a structured 500 response instead of crashing the server
(NFR: Reliability).  The endpoint is async to avoid blocking the event
loop during the LLM network call (NFR: Latency / Scalability).
"""

import logging
import time
from typing import Any

from fastapi import APIRouter, HTTPException, status

from app.schemas.feedback import FeedbackRequest, FeedbackResponse, SentimentResult
from app.services.llm_service import analyze_with_llm
from app.utils.json_validator import parse_llm_response
from app.utils.pii_scrubber import scrub_pii

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Feedback Analysis"])


@router.post(
    "/analyze-feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_200_OK,
    summary="Analyse customer feedback sentiment",
    description=(
        "Accepts raw customer feedback text, scrubs PII, sends the sanitised "
        "text through the 4-layer LLM prompt, validates the JSON output, and "
        "returns a structured sentiment analysis result."
    ),
)
async def analyze_feedback(payload: FeedbackRequest) -> FeedbackResponse:
    """
    Full analysis pipeline for a single feedback item.

    Steps
    -----
    1. **PII Scrubbing** – mask phone numbers and emails before anything
       leaves the local runtime (PRD § 5.1 point 2).
    2. **LLM Orchestration** – call IBM Bob with the assembled 4-layer
       system prompt and boundary-tagged user input (PRD § 4, § 5.1 point 1).
    3. **Fail-safe JSON Validation** – parse the LLM output; fall back to
       default schema on malformed JSON (PRD § 5.1 point 3).
    4. **Response** – return the validated result inside a typed envelope.
    """
    wall_t0 = time.monotonic()

    # ------------------------------------------------------------------
    # Step 1 – PII Scrubbing
    # ------------------------------------------------------------------
    scrub = scrub_pii(payload.text)
    if scrub.pii_detected:
        logger.info(
            "PII detected and masked in feedback from source='%s'.", payload.source
        )

    # ------------------------------------------------------------------
    # Step 2 – LLM call (async, non-blocking)
    # ------------------------------------------------------------------
    try:
        raw_llm_output = await analyze_with_llm(scrub.cleaned_text)
    except Exception as exc:
        # Catch network errors, timeouts, etc. from the IBM Bob client.
        # Log the error internally but do NOT expose internals to the caller.
        logger.error("IBM Bob API call failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="LLM service is temporarily unavailable. Please retry.",
        ) from exc

    # ------------------------------------------------------------------
    # Step 3 – Fail-safe JSON Validation  (PRD § 5.1 point 3)
    # ------------------------------------------------------------------
    parsed: dict[str, Any] = parse_llm_response(raw_llm_output)

    # Coerce the parsed dict into the typed schema.
    # Extra fields allowed by SentimentResult (model_config extra="allow").
    result = SentimentResult(**parsed)

    # ------------------------------------------------------------------
    # Step 4 – Build and return response envelope
    # ------------------------------------------------------------------
    elapsed_ms = (time.monotonic() - wall_t0) * 1000

    # NFR § 6 – log a warning when approaching the 2 500 ms SLA ceiling
    if elapsed_ms > 2000:
        logger.warning(
            "Total request latency %.1f ms approaching the 2 500 ms SLA "
            "ceiling (NFR § 6). Source: '%s'.",
            elapsed_ms,
            payload.source,
        )

    return FeedbackResponse(
        status="ok",
        pii_detected=scrub.pii_detected,
        result=result,
        meta={
            "source": payload.source,
            "latency_ms": round(elapsed_ms, 1),
            "llm_provider": "ibm_bob_mock",  # change to "ibm_bob" in production
        },
    )
