"""
utils/json_validator.py
-----------------------
PRD § 5.1 point 3 – Fail-safe Validation Layer.

The LLM output is probabilistic; it CAN produce malformed JSON even with
Layer-4 prompt enforcement.  This module provides a defensive parsing
wrapper that guarantees a structurally valid dict is always returned to
upstream callers, preventing downstream crashes (NFR: Reliability).

Design choice: we try a lightweight cleanup pass (strip markdown fences)
before falling back to the default schema.  This handles the V2 iteration
failure mode described in PRD § 7 (JSON wrapped in ```json ... ```).
"""

import copy
import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Default / fallback schema  (PRD § 5.1 point 3)
# ---------------------------------------------------------------------------
_DEFAULT_SCHEMA: dict[str, Any] = {
    "sentimen": "GAGAL_PARSING",
    "urgensi": "TIDAK_DIKETAHUI",
    "aspek": ["Umum"],
    "analisis_sarkasme": False,
}

# Regex to strip  ```json ... ```  or bare ``` ... ``` wrappers
_MARKDOWN_FENCE = re.compile(
    r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE
)


def _strip_markdown_fence(raw: str) -> str:
    """Remove markdown code-fence wrappers that the LLM sometimes adds."""
    match = _MARKDOWN_FENCE.search(raw)
    return match.group(1) if match else raw


def parse_llm_response(raw_response: str) -> dict[str, Any]:
    """
    Attempt to parse *raw_response* as JSON with a two-stage strategy:

    1. Direct ``json.loads()`` – handles well-formed output (happy path).
    2. Strip markdown fences, then retry ``json.loads()``.
    3. If both fail, log a warning and return :data:`_DEFAULT_SCHEMA`.

    This approach fulfils the fail-safe contract from PRD § 5.1 point 3
    without introducing any external library dependency.

    Parameters
    ----------
    raw_response:
        The raw string returned by the LLM / IBM Bob API.

    Returns
    -------
    dict
        Parsed result or the guaranteed-safe default schema.
    """
    # Stage 1 – direct parse
    try:
        return json.loads(raw_response)
    except (json.JSONDecodeError, ValueError):
        pass  # move to stage 2

    # Stage 2 – strip markdown fences, retry
    cleaned = _strip_markdown_fence(raw_response).strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, ValueError):
        pass  # fall through to default

    # Stage 3 – fail-safe fallback
    logger.warning(
        "LLM response could not be parsed as JSON. "
        "Activating fail-safe default schema. Raw response: %r",
        raw_response[:200],  # truncate to avoid log flooding
    )
    return copy.deepcopy(_DEFAULT_SCHEMA)  # deep copy to avoid shared mutable state
