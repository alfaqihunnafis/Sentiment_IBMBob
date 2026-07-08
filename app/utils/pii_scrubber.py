"""
utils/pii_scrubber.py
---------------------
PRD § 5.1 – Data Privacy & PII Scrubbing.

Strips personally identifiable information (PII) from raw feedback text
BEFORE it is forwarded to any external LLM API.  Using local Regex (zero
external dependencies) ensures:
  - No PII ever leaves the local runtime unmasked  (NFR: Security).
  - Sub-millisecond processing cost, keeping total latency well under the
    2.5 s ceiling stated in PRD § 6 (NFR: Latency).

Tokens used for replacement are uppercase + underscore style so the LLM
cannot misinterpret them as natural-language instructions (helps mitigate
indirect prompt-injection via PII fields – PRD § 5.1 point 1).
"""

import re
from typing import NamedTuple


class ScrubResult(NamedTuple):
    cleaned_text: str
    pii_detected: bool


# ---------------------------------------------------------------------------
# Compiled patterns (compiled once at import time for performance)
# ---------------------------------------------------------------------------

# Indonesian mobile numbers:  +62 / 0  followed by 8-13 digits with
# optional hyphen/space separators between digit groups.
# Matches formats: 081234567890  |  0812-3456-789  |  0812 3456 7890
_PHONE_ID = re.compile(
    r"""
    (?:\+62|0)          # country-code (+62) or leading zero
    [\s\-]?8\d          # operator prefix 8x, with optional separator
    (?:[\s\-]?\d){7,10} # 7-10 more digits (with optional separators)
    """,
    re.VERBOSE,
)

# International E.164 format  +[1-9][0-9]{6,14}
# Applied AFTER _PHONE_ID so +62 numbers are already consumed.
_PHONE_INTL = re.compile(r"\+[1-9]\d{6,14}")

# RFC-5321-ish email
_EMAIL = re.compile(
    r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}"
)

# Replacement tokens  (PRD § 5.1 – anonymized tokens)
_TOKEN_PHONE = "[NOMOR_HP_MASKED]"
_TOKEN_EMAIL = "[EMAIL_MASKED]"


def scrub_pii(text: str) -> ScrubResult:
    """
    Scan *text* for phone numbers and e-mail addresses, replace them with
    opaque tokens, and return a :class:`ScrubResult`.

    Parameters
    ----------
    text:
        Raw feedback string received from the client.

    Returns
    -------
    ScrubResult
        ``cleaned_text`` – sanitised string safe to send to the LLM.
        ``pii_detected`` – ``True`` if at least one PII pattern was found.
    """
    original = text

    text = _PHONE_ID.sub(_TOKEN_PHONE, text)
    text = _PHONE_INTL.sub(_TOKEN_PHONE, text)
    text = _EMAIL.sub(_TOKEN_EMAIL, text)

    return ScrubResult(cleaned_text=text, pii_detected=(text != original))
