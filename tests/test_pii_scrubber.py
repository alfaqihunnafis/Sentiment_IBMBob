"""
tests/test_pii_scrubber.py
--------------------------
Unit tests for the PII scrubbing utility.
Covers phone (Indonesian + international) and email masking.
"""

from app.utils.pii_scrubber import scrub_pii


def test_no_pii():
    text = "Aplikasi keren, pengiriman cepat!"
    result = scrub_pii(text)
    assert result.cleaned_text == text
    assert result.pii_detected is False


def test_email_masked():
    result = scrub_pii("Hubungi saya di user.test@example.com ya.")
    assert "[EMAIL_MASKED]" in result.cleaned_text
    assert "user.test@example.com" not in result.cleaned_text
    assert result.pii_detected is True


def test_indonesian_phone_masked():
    result = scrub_pii("Nomor saya 08123456789 tolong dihubungi.")
    assert "[NOMOR_HP_MASKED]" in result.cleaned_text
    assert "08123456789" not in result.cleaned_text
    assert result.pii_detected is True


def test_phone_with_country_code_masked():
    result = scrub_pii("WhatsApp saya +6281234567890.")
    assert "[NOMOR_HP_MASKED]" in result.cleaned_text
    assert result.pii_detected is True


def test_multiple_pii_in_one_text():
    result = scrub_pii(
        "Email: admin@sentibob.id, HP: 0812-3456-789. Terima kasih."
    )
    assert "[EMAIL_MASKED]" in result.cleaned_text
    assert "[NOMOR_HP_MASKED]" in result.cleaned_text
    assert result.pii_detected is True
