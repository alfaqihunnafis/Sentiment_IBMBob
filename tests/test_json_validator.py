"""
tests/test_json_validator.py
-----------------------------
Unit tests for the fail-safe JSON validation layer.
PRD § 5.1 point 3.
"""

from app.utils.json_validator import parse_llm_response


def test_valid_json_passthrough():
    raw = '{"sentimen": "POSITIF", "urgensi": "RENDAH", "aspek": ["UI/UX"], "analisis_sarkasme": false}'
    result = parse_llm_response(raw)
    assert result["sentimen"] == "POSITIF"
    assert result["urgensi"] == "RENDAH"


def test_markdown_fence_stripped():
    raw = '```json\n{"sentimen": "NEGATIF", "urgensi": "TINGGI", "aspek": ["Pembayaran"], "analisis_sarkasme": true}\n```'
    result = parse_llm_response(raw)
    assert result["sentimen"] == "NEGATIF"
    assert result["analisis_sarkasme"] is True


def test_bare_fence_stripped():
    raw = '```{"sentimen": "NETRAL", "urgensi": "RENDAH", "aspek": ["Umum"], "analisis_sarkasme": false}```'
    result = parse_llm_response(raw)
    assert result["sentimen"] == "NETRAL"


def test_malformed_json_returns_default_schema():
    raw = "Berikut hasilnya: sentimen positif karena pujian."
    result = parse_llm_response(raw)
    assert result["sentimen"] == "GAGAL_PARSING"
    assert result["urgensi"] == "TIDAK_DIKETAHUI"
    assert result["aspek"] == ["Umum"]


def test_empty_string_returns_default_schema():
    result = parse_llm_response("")
    assert result["sentimen"] == "GAGAL_PARSING"


def test_default_schema_is_fresh_copy():
    """Mutating one result must not affect the next call."""
    r1 = parse_llm_response("bad json")
    r1["aspek"].append("Extra")
    r2 = parse_llm_response("also bad")
    assert r2["aspek"] == ["Umum"]
