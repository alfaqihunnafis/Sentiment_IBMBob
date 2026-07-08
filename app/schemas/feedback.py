"""
schemas/feedback.py
-------------------
Pydantic models that define the request/response contract for the
`POST /api/v1/analyze-feedback` endpoint.

Using Pydantic v2-compatible syntax.  These models serve as both:
  - Input validation (FastAPI auto-rejects malformed bodies with HTTP 422).
  - OpenAPI schema generation (visible in /docs and /redoc).
"""

from typing import Any
from pydantic import BaseModel, Field, field_validator


class FeedbackRequest(BaseModel):
    """
    Payload sent by the caller to the analysis endpoint.

    Fields
    ------
    text:
        Raw feedback text from the customer.  May contain PII; the backend
        will scrub it before forwarding to the LLM (PRD § 5.1 point 2).
    source:
        Optional origin channel for analytics aggregation (e.g. "AppStore",
        "PlayStore", "Ticket").
    """

    text: str = Field(
        ...,
        min_length=3,
        max_length=5000,
        description="Raw customer feedback text.",
        examples=["Aplikasi ini bagus, tapi fitur pembayaran sering error."],
    )
    source: str = Field(
        default="unknown",
        max_length=64,
        description="Originating feedback channel.",
        examples=["AppStore", "PlayStore", "SupportTicket"],
    )

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Feedback text must not be blank or whitespace only.")
        return v.strip()


class SentimentResult(BaseModel):
    """
    Structured analysis result from the LLM, after JSON validation.

    Maps directly to the output schema defined in PRD § 4 (Layer 3 examples)
    and the fail-safe default in PRD § 5.1 point 3.
    """

    sentimen: str = Field(description="POSITIF | NEGATIF | NETRAL | GAGAL_PARSING")
    urgensi: str = Field(description="TINGGI | RENDAH | TIDAK_DIKETAHUI")
    aspek: list[str] = Field(description="List of product aspects mentioned.")
    analisis_sarkasme: bool = Field(default=False)

    # Allow extra fields that the LLM may include (future-proof)
    model_config = {"extra": "allow"}


class FeedbackResponse(BaseModel):
    """
    Full API response envelope.

    Fields
    ------
    status:
        "ok" on success; "error" if an unexpected exception was raised.
    pii_detected:
        Whether the scrubber found and masked PII in the original text.
        Useful for audit logging without exposing the actual PII.
    result:
        The structured sentiment analysis from the LLM.
    meta:
        Optional metadata dict (latency, prompt version, etc.).
    """

    status: str = Field(default="ok")
    pii_detected: bool = Field(default=False)
    result: SentimentResult
    meta: dict[str, Any] = Field(default_factory=dict)
