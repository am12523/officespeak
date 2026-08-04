# OfficeSpeak AI

A workplace communication assistant that rewrites messages for a chosen audience, tone, and channel while preserving the sender's intent — with an itemized explanation of each change and reproducible quality metrics.

**Live:** https://officespeak.onrender.com/ · **API docs:** https://officespeak.onrender.com/docs

Built with React, FastAPI, Google Gemini, and PostgreSQL; containerized with Docker and deployed on Render.

> The live instance runs on a free tier that suspends when idle. The first request after a period of inactivity takes roughly 30 seconds while the service resumes; subsequent requests are fast.

---

## Overview

Given a casual or unpolished message, OfficeSpeak produces a rewrite adapted to a selected voice (e.g. Professional, Diplomatic, Executive) and channel (Chat, Email, in person, performance review, client call). Each result includes a redline of what changed and why, and a before/after score card covering readability, corporate-jargon density, and professionalism.

The design goal was not "make text sound corporate" — a well-worn premise — but to treat the surrounding problems seriously: preserving the sender's actual intent, adapting register to context, explaining the reasoning behind each edit, and measuring the output with methods that are defensible rather than decorative.

---

## Features

- **Seven voices** — Professional, Assertive, Diplomatic, Executive, HR, Technical, and Passive-aggressive — each a distinct register rather than a single tone axis.
- **Stackable adjustments** — modifiers such as *more concise, more polite, less emotional, easier to understand, bullet points,* or *grammar-only* can be layered onto any voice.
- **Channel awareness** — the same message is rewritten differently for chat, email, spoken conversation, a performance review, or a client call; spoken channels avoid written artifacts like salutations and sign-offs.
- **Redline explanations** — every change is itemized as `original → replacement` with a one-line rationale.
- **Reverse mode** — translates corporate-speak back into plain English, with a concise reading of the underlying message.
- **Compare voices** — renders one message across all seven voices in a single request.
- **Refinement loop** — iterative revisions (shorter, softer, more direct, or a free-text instruction) operate on the previous output and re-score the result.
- **Intent boundaries** — messages with no professional equivalent are identified as such rather than rewritten into fabricated content.
- **Analytics** — session and persistent server-side metrics: request volume, voice and channel distribution, average professionalism lift, most-rewritten phrases, token usage, per-request cost, and latency.

---

## Measurement methodology

The three quality scores are computed by different means depending on whether the underlying property has a well-defined formula. This is a deliberate departure from the common pattern of asking a language model to score its own output, which is neither reproducible nor independently meaningful.

| Metric | Method | Deterministic |
|---|---|---|
| Readability | Flesch Reading Ease, from syllable, word, and sentence counts | Yes |
| Buzzword density | Matched against a 138-entry corporate-jargon lexicon, longest phrases resolved first | Yes |
| Professionalism | Language-model judgment; register and appropriateness have no closed-form definition | No — and labeled as such in the interface |

The two deterministic metrics are implemented identically in Python (backend) and JavaScript (client), with tests asserting that both implementations produce the same values. The interface distinguishes measured scores from model-judged ones rather than presenting all three as equivalent.

---

## Architecture

```
┌─────────────┐   POST /api/translate     ┌──────────────────────────────┐
│   React     │  {text, voice, channel,   │           FastAPI            │
│   (Vite)    │───adjustments, mode}──────▶│                              │
│             │                            │  prompts.py   versioned      │
│  redline •  │◀───{rewrite, redline,──────│               templates      │
│  scores  •  │      scores, meta}         │  llm.py       provider layer │
│  analytics  │                            │               + retry/fallback│
└─────────────┘                            │  metrics.py   deterministic  │
                                           │               scoring        │
                                           │  analytics.py aggregation    │
                                           └──────────┬─────────┬─────────┘
                                                      │         │
                                              Google Gemini  PostgreSQL
                                             (free tier)    (persistence
                                                             + analytics)
```

**Stack:** React (Vite), FastAPI, SQLAlchemy, Google Gemini, PostgreSQL (SQLite for local development), Docker, Render, Neon Postgres.

A single Dockerfile builds the frontend and serves it through FastAPI from one origin, keeping the deployment to a single service without cross-origin configuration.

---

## Design and engineering notes

**Provider abstraction with model fallback.** The LLM layer dispatches on a provider setting (Gemini or Anthropic) and, when a model is retired upstream, walks a configurable fallback chain automatically. This proved necessary in practice when a default model was withdrawn for new API users ahead of its announced retirement; the abstraction contained the change to configuration rather than code.

**Latency instrumentation.** Each request records its own server-side latency. When response times became intermittently high, this made it straightforward to attribute the delay to a preview model's queueing behavior rather than application code, and to resolve it by moving to a stable model — reducing median latency from roughly 46 seconds to about 2.

**Defensive response parsing.** Language-model output is not guaranteed to be well-formed JSON. The parser repairs control characters within string values, locates the intended object boundary with a string-aware scan, and tolerates trailing commas, with a set of tests covering the observed failure modes.

**Prompt design as correctness.** Several behaviors were specified and tested at the prompt level — for example, preserving the direction of criticism so that feedback about another party is not inadvertently reframed as the sender's own shortcoming, and correctly declining to rewrite messages that have no professional equivalent.

**Transient-error handling.** Rate-limit and upstream-overload responses are retried with exponential backoff, while genuine client errors fail immediately; provider timeouts are bounded and treated as retryable.

---

## Testing

```bash
cd backend && pytest
```

The suite comprises 46 tests that run offline with the language model mocked, covering deterministic metrics with exact expected values, Python/JavaScript parity, prompt-template contracts, model-fallback behavior, transient-error retry logic, malformed-response repair, and API integration (persistence, validation, feedback, and analytics aggregation).

---

## Running locally

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
export GEMINI_API_KEY=...          # free key: https://aistudio.google.com/apikey
uvicorn app.main:app --reload      # http://localhost:8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

The full stack, including PostgreSQL, can also be run with Docker:

```bash
cp .env.example .env               # add GEMINI_API_KEY
docker compose up --build
```

---

## API

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/translate` | Rewrite, decode, compare, or refine; persists the request and returns token, cost, and latency metadata |
| `POST` | `/api/feedback` | Records feedback on a result |
| `GET` | `/api/analytics/summary` | Aggregated analytics |
| `GET` | `/api/analytics/recent` | Recent requests |
| `GET` | `/health` | Service status and active model |

Interactive documentation is generated at [`/docs`](https://officespeak.onrender.com/docs).
