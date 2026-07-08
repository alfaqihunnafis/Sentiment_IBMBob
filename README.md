# SentiBob — Customer Feedback Sentiment Analyzer

> **Version:** 1.0.0 PoC/MVP  
> **Stack:** Python 3.10+ · FastAPI · Pydantic v2 · IBM Bob LLM (mock)

---

## Project Structure

```
sentibob/
├── app/
│   ├── config.py               # Centralised settings (pydantic-settings)
│   ├── main.py                 # FastAPI app factory + health probes
│   ├── prompts/
│   │   └── system_prompt.py    # 4-Layer Prompt Architecture (PRD § 4)
│   ├── routers/
│   │   └── feedback.py         # POST /api/v1/analyze-feedback
│   ├── schemas/
│   │   └── feedback.py         # Request / Response Pydantic models
│   ├── services/
│   │   └── llm_service.py      # IBM Bob orchestration + XML boundary tags
│   └── utils/
│       ├── json_validator.py   # Fail-safe JSON parsing (PRD § 5.1 point 3)
│       └── pii_scrubber.py     # PII masking via Regex (PRD § 5.1 point 2)
├── tests/
│   ├── test_feedback_endpoint.py
│   ├── test_json_validator.py
│   └── test_pii_scrubber.py
├── .env.example
├── .gitignore
├── pytest.ini
└── requirements.txt
```

---

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy and configure environment variables
cp .env.example .env
# Edit .env and set IBM_BOB_API_KEY

# 4. Run the development server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 5. Interactive API docs
# http://localhost:8000/docs
```

---

## Running Tests

```bash
cd sentibob
pytest -v
```

---

## Key Design Decisions (mapped to PRD)

| PRD Section | Implementation |
| :--- | :--- |
| § 4 – 4-Layer Prompt Architecture | `app/prompts/system_prompt.py` – each layer is a named constant, assembled by `build_system_prompt()` |
| § 5.1 point 1 – Prompt Injection | User text is wrapped in `<user_review>…</user_review>` XML boundary tags in `llm_service.py` |
| § 5.1 point 2 – PII Scrubbing | `utils/pii_scrubber.py` – Regex masks phone numbers and emails **before** any LLM call |
| § 5.1 point 3 – Fail-safe Validation | `utils/json_validator.py` – two-stage parse (direct → strip fences → default schema) |
| § 6 – Latency NFR (≤ 2 500 ms) | Async endpoint + latency warnings in both `llm_service.py` and `routers/feedback.py` |
| § 6 – Scalability (10 k req/hr) | `pika` included in `requirements.txt`; plug in a RabbitMQ worker to offload heavy traffic |

---

## Replacing the Mock IBM Bob Client

In [`app/services/llm_service.py`](app/services/llm_service.py) replace the body of `_call_ibm_bob_mock` with:

```python
import httpx
from app.config import settings

async with httpx.AsyncClient() as client:
    resp = await client.post(
        settings.IBM_BOB_API_URL,
        json={"system": system_prompt, "user": user_message, "temperature": 0.0},
        headers={"Authorization": f"Bearer {settings.IBM_BOB_API_KEY}"},
        timeout=settings.IBM_BOB_TIMEOUT_SECONDS,
    )
    resp.raise_for_status()
    return resp.json()["output"]
```

---

## Roadmap (PRD § 8)

- [ ] **Vector RAG** – integrate a vector DB with Indonesian slang glossary  
- [ ] **Auto-Escalation Engine** – Slack / Jira webhook on `NEGATIF + TINGGI + Pembayaran`  
- [ ] **RabbitMQ Worker** – separate consumer process for async 10 k req/hr throughput  
- [ ] **Real IBM Bob Client** – replace mock with authenticated `httpx` call  
