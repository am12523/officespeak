# OfficeSpeak

Paste what you actually want to say. OfficeSpeak rewrites it for work and shows what it changed and why.

**[Open the app](https://officespeak.onrender.com/)** · [API docs](https://officespeak.onrender.com/docs) · it runs on a free server that sleeps, so the first load can take a minute

[![A casual message rewritten, with scores and a list of changes](docs/screenshot.png)](https://officespeak.onrender.com/)

React, FastAPI, PostgreSQL and Google Gemini. One Docker container on Render, 51 tests.

## What it does

- Rewrites a message in one of seven voices, from Diplomatic to Passive-aggressive, for chat, email, a review or something you will say out loud
- Lists every change with a reason
- Scores the message before and after
- Turns corporate speak back into plain English
- Shows all seven voices side by side, or revises a result ("shorter", "mention the Friday deadline")
- Refuses to invent a professional version of something that is only an insult

## Decisions worth explaining

**The model doesn't grade its own work.** Asking a language model to score its own rewrite gives a different number each time. Two of the three scores have formulas, so I compute them:

| Score | How | Same every time |
|---|---|---|
| Readability | Flesch Reading Ease | Yes |
| Buzzword density | Match against 138 jargon phrases, longest first | Yes |
| Professionalism | Model's opinion, labelled "AI-judged" on screen | No |

**Criticism has to keep its direction.** Early versions sometimes flipped a complaint about someone else into the sender's own shortcoming. The prompt now has rules about who is saying what about whom, with a worked example, and tests check that those rules stay in it.

**Model names expire.** Google withdrew my default model for new users. The app now tries a list of fallback models when it sees that specific error, and any other error surfaces right away.

**Measure latency per request.** Responses started taking about 46 seconds. Because each request stores its own model time, I could see the delay was a preview model's queue and not my code. Switching models brought it to about 2 seconds.

## Bugs I fixed in December 2026

| Problem | Cause | Fix |
|---|---|---|
| The first rewrite after a quiet spell failed with a 500 | The free Postgres tier drops idle connections, and the app reused a dead one | Check connections before use. If saving fails anyway, the user still gets the rewrite |
| A slow model gave a bare 500 | Network timeouts were never caught | They count as temporary errors now: retried, then a readable message |
| The public analytics endpoint returned what people had typed | It was built for debugging and stayed open | It returns counts only, and a test checks that no message text gets out |
| The browser and the server gave different scores | The JavaScript word list was missing four phrases, and 6.25 rounded differently | One list each, plus a test that runs both and compares them |

## How it fits together

```
React page  ──POST /api/translate──▶  FastAPI  ──▶  prompts.py   builds the prompt
            ◀── rewrite, changes ───           ──▶  llm.py       calls Gemini, retries, falls back
                scores, cost                   ──▶  metrics.py   readability and buzzwords
                                               ──▶  Postgres     one row per request
```

| Method | Path | |
|---|---|---|
| POST | `/api/translate` | Rewrite, decode, compare or refine |
| POST | `/api/feedback` | Thumbs up or down |
| GET | `/api/analytics/summary` | Counts, tokens, cost, average time |
| GET | `/api/analytics/recent` | Recent requests, without their text |
| GET | `/health` | Status and current model |

## Run it

```bash
cp .env.example .env        # add a free key from aistudio.google.com/apikey
docker compose up --build   # page on localhost:4173, API on localhost:8000
```

Tests need no key, since the model is replaced by a fake:

```bash
cd backend && pip install -r requirements.txt && pytest
```

## What I would do next

- A rate limit per visitor. The free model quota is shared, so one person could use it up.
- A test set of real messages with human ratings, to see whether "professionalism" agrees with people.
