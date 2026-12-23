# AI Internship & Job Search Agent

A Python portfolio MVP by Ece Harmankaya for discovering internship opportunities, evaluating CV fit, and preparing application materials for human review.

## What it does

- Polls public Greenhouse and Lever ATS data and uses Brave Search for additional public web leads.
- Uses structured OpenAI outputs for CV-to-role fit scoring, eligibility checks, and tailored email and cover-letter drafts.
- Persists jobs, duplicate checks and reporting state in SQLite.
- Produces PDF cover letters and MIME email drafts with attachments.
- Generates hourly approval digests. In live mode, only the configured owner receives the digest; applications remain in iCloud Drafts.
- Supports either the built-in scheduler or optional n8n workflows. Docker Compose runs the local services.

```mermaid
flowchart LR
  A[Public ATS and search] --> B[Python ingestion]
  B --> C[(SQLite queue)]
  C --> D[CV fit and structured LLM output]
  D --> E{Eligibility and verification}
  E -->|Verified and eligible| F[Application draft and PDFs]
  E -->|Unverified| G[Lead for manual review]
  F --> H[Local outbox or iCloud Drafts]
  G --> I[Hourly owner-only digest]
  H --> I
```

## Stack

Python, FastAPI, OpenAI API, Brave Search API, SQLite, Pydantic, n8n, Docker Compose, ReportLab, IMAP and SMTP.

## Run locally

1. Copy `.env.example` to `.env`. Set the API keys and a long random `AGENT_TOKEN`. Replace the placeholder profile in `config/sources.json` and put your own CV in `data/cv.pdf`.
2. Leave `LIVE_MAIL=false` and `INTERNAL_SCHEDULER=true` for initial dry runs.
3. Start the service: `docker compose up -d --build`.
4. Check the local endpoint: `curl http://localhost:8000/health`.
5. Inspect files in `data/outbox/` and `data/digests/` before enabling anything live.

For optional iCloud integration, set `OWNER_EMAIL`, `ICLOUD_EMAIL`, and `APPROVAL_EMAIL` to your own same account and provide an Apple app-specific password. Set `CANDIDATE_NAME` to your name. The application rejects a mismatched approval address and never automatically sends application emails or LinkedIn messages.

Optional n8n workflows are in `n8n/`; replace the placeholder auth token and activate either n8n or the internal scheduler, not both.

## Tests

```sh
pip install -r requirements.txt
python -m unittest discover -s tests -v
```

The test suite includes local attachment generation, duplicate handling, digest behavior, eligibility gating and the owner-only recipient guard. No live API or email calls are needed for these tests.

## Current status and limitations

This is a local MVP, not a production service. Live API calls, real job boards, iCloud integration, and importing the n8n workflows require setup and end-to-end validation. Search snippets are unverified leads until confirmed. Matching scores are heuristic fit scores rather than hiring probabilities. API rate limits and costs apply.

Never commit your private CV, real `.env`, app passwords, generated drafts, or SQLite database. The project includes placeholder configuration only.

[Türkçe kurulum ve mimari notları](README.tr.md)
