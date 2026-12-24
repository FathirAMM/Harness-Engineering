# Harness Engineering — Multi-Agent Support Demo

A small FastAPI web app demonstrating a multi-agent customer support system built with [LangGraph](https://github.com/langchain-ai/langgraph). A user's message is passed through a guardrail check, routed to a specialist agent (technical, billing, or general), and then polished by a reviewer agent before being returned as the final answer.

## How it works

The core logic lives in a LangGraph `StateGraph` (see [graph.py](graph.py)):

```text
START
  │
  ▼
guardrail ──(blocked)──► END
  │
  ▼ (allowed)
router
  │
  ├─► technical_agent ─┐
  ├─► billing_agent   ─┼─► reviewer ─► END
  └─► general_agent   ─┘
```

1. **Guardrail** — a deterministic safety check (see [rules.py](rules.py)) that blocks dangerous requests (asking for someone's password, stealing credentials, full card numbers) and **removes card numbers and passwords** a customer pastes (checked with the Luhn card checksum), so they never reach an LLM.
2. **Router** — deterministic keyword-based routing (no LLM call). It counts whole-word matches for technical and billing words and picks the bigger group; with no matches the route is `general`.
3. **Specialist agents** — one of three agents (`technical_agent`, `billing_agent`, `general_agent`) drafts an answer using an LLM, each with its own system prompt and constraints.
4. **Reviewer** — a final LLM pass that checks the draft for clarity, relevance, safety, and unsupported claims, and rewrites it if needed.

Every node appends a human-readable step to a `trace` list, so the full decision path is returned alongside the final answer — useful for understanding *why* the system responded the way it did.

All agent logic (prompts and LLM calls) lives in [agents.py](agents.py); the graph wiring and state machine live in [graph.py](graph.py); the web server lives in [app.py](app.py).

### LLM provider

Agents use [Groq](https://groq.com/) via `langchain-groq`, calling the `openai/gpt-oss-20b` model with `temperature=0.2`.

## Project structure

```text
.
├── app.py            # FastAPI app: serves the chat UI and /api/chat endpoint
├── graph.py           # LangGraph state graph: guardrail → router → agent → reviewer
├── rules.py           # Guardrail and router rules (plain Python, unit-tested)
├── tests/             # Tests for rules.py (no API key needed)
├── agents.py          # Agent implementations (technical, billing, general, reviewer)
├── templates/
│   └── index.html     # Chat UI (Jinja2 template)
├── static/
│   ├── script.js       # Frontend chat logic
│   └── style.css        # Frontend styling
├── requirements.txt    # Pinned dependencies (pip)
├── pyproject.toml      # Project metadata / uv build config
└── .python-version     # Python 3.12
```

## Requirements

- Python 3.12+
- A [Groq API key](https://console.groq.com/keys)

## Setup

1. **Clone and enter the project directory.**

2. **Create a virtual environment and install dependencies.**

   Using `pip`:

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # on Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

   Or using [`uv`](https://docs.astral.sh/uv/):

   ```bash
   uv sync
   ```

3. **Configure environment variables.**

   Create a `.env` file in the project root:

   ```env
   GROQ_API_KEY=your_groq_api_key_here
   # optional
   GROQ_MODEL=openai/gpt-oss-20b
   ```

## Running the app

```bash
python app.py
```

This starts the FastAPI server (via `uvicorn`) on `http://0.0.0.0:8080` with hot-reload enabled.

Alternatively, run it directly with uvicorn:

```bash
uvicorn app:app --host 0.0.0.0 --port 8080 --reload
```

Then open [http://localhost:8080](http://localhost:8080) in your browser to use the chat interface (Ctrl+Enter sends).

`GET /health` shows that the server is up and which model it uses.

## Tests

```bash
python -m unittest discover -s tests -v
```

## API

### `POST /api/chat`

Send a customer support question and receive a routed, reviewed answer.

**Request body:**

```json
{
  "message": "I'm getting a 500 error when I call the API"
}
```

**Response body:**

```json
{
  "route": "technical",
  "answer": "...",
  "trace": [
    "Guardrail checked the request",
    "Router selected: technical",
    "Technical Agent created a draft",
    "Reviewer Agent checked the answer"
  ]
}
```

- `route` — which specialist handled the question (`technical`, `billing`, `general`, or `blocked`).
- `answer` — the final, reviewer-approved response.
- `trace` — an ordered list of the steps the graph executed, for observability/debugging.

Errors: `422` for an empty or too-long message (max 4000 characters), `503` when `GROQ_API_KEY` is missing, `502` when the AI service fails. The response has a `detail` field explaining why.

## Safety notes

This is a demo/learning project, not a production-hardened system:

- The guardrail uses a small set of patterns and a card-number check — it is illustrative, not a real moderation layer.
- Billing responses are constrained to a hardcoded demo policy (Starter $10/mo, Pro $25/mo) and are instructed never to confirm refunds or request sensitive payment details.
- No conversation memory or persistence is implemented — each request is stateless.
