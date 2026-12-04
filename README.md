# Wordwell — personalized vocabulary through reading

Hackathon prototype (personalization track). Students learn English vocabulary by reading real,
openly licensed articles that are chosen for the words *they* still need to remember.

The full build plan (stages, priorities, risks) is in the team doc. This repo is the **Stage 0 starter**:
the API contract, a working mock backend, the database schema, collection helpers, and the current UI.

## Quick start (everyone)

```bash
git clone <repo-url> wordwell && cd wordwell
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                 # leave MOCK_MODE=1 for now
uvicorn backend.main:app --reload
```

- App: <http://localhost:8000>
- API docs (try every endpoint in the browser): <http://localhost:8000/docs>
- Tests: `python -m pytest -q`

In Swagger, add the header `X-User-Id: u_aziza` (student), `u_javohir` (second student) or `u_teacher`.

## Folder map

| Path | What it is | Owner |
| --- | --- | --- |
| `docs/api.md` | **The API contract.** Change it first, then the code, then tell the others | Everyone |
| `backend/main.py` | FastAPI routes (all under `/api`), serves `frontend/` at `/` | Person 2 |
| `backend/mock_store.py` | In-memory mock that returns the contract's JSON | Person 2 |
| `backend/schema.sql` | PostgreSQL tables for the real backend | Person 2 |
| `ingest/` | Collection: `run_all.py`, one script per source, `config.py` (what to collect), `common.py` (cleaning, splitting, cache) | Person 1 |
| `data/readings.jsonl` | All collected readings, one per line (input for Stage 2) | Person 1 |
| `frontend/index.html` | The current prototype UI (unchanged, now also loads `api.js`) | Person 3 |
| `frontend/api.js` | One function per endpoint + `renderParagraph()` for highlights | Person 3 |
| `tests/` | Tests for the mock logic and the collection helpers | Everyone |

## Collecting the articles (Stage 1)

One command collects everything from Simple English Wikipedia, Frontiers for Young Minds and Global Voices:

```bash
python -m ingest.run_all --quick     # 2-minute test first: check data/spot_check.txt looks clean
python -m ingest.run_all             # full run: ~200 + ~60–100 + ~40 readings, about 20–30 minutes
```

Then open:
- `data/collection_report.md`: readings per source and topic, plus **coverage for each demo word**
  ("NO" means the word appears in fewer than 3 readings; pick another demo word or add search terms)
- `data/spot_check.txt`: 10 random readings. Read them: no menus, captions, references or author bios.

Change topics, search terms, feeds or how many readings to keep in `ingest/config.py`.
Every download is cached in `data/raw/`, so running again only fetches what is new.
Run one source alone with `python -m ingest.simplewiki` (or `frym`, `globalvoices`), then
`python -m ingest.run_all --merge-only` to rebuild `data/readings.jsonl` and the report.

If a source page changes its layout and returns nothing, the run continues with the others;
Simple Wikipedia alone is enough for the demo.

## Who does what

| Person | Owns | Stages | First task after Stage 0 |
| --- | --- | --- | --- |
| 1 — Content & AI | Collection, cleaning, lemma index, levels, coverage report, AI prompts, gloss cache | 1, 2, 5 | Run `python -m ingest.run_all`, check the report and spot check, commit `data/readings.jsonl` |
| 2 — Backend & engine | Database, real API, personalization engine, teacher endpoints, seed data, deploy | 3, 4, 7, 8 | Load `schema.sql` into the shared Postgres; write the import of `readings.jsonl` |
| 3 — Frontend & demo | Connect the UI to the API, bug fixes, teacher screens, testing, demo, slides | 6, 7, 8 | User picker + Read & learn page on the **mock** API (`api.topics`, `api.startPlan`, `renderParagraph`) |

The mock API already supports the whole loop (topic → 3 readings → check → one word rotated),
so Person 3 never waits for Person 2. Person 2 replaces mock calls with real ones route by route;
URLs and JSON stay the same.

## Stage 0 checklist

- [ ] Create the GitHub repo and push this folder; add the other two as collaborators
- [ ] Everyone: Quick start works, `/docs` opens, `python -m pytest -q` passes
- [ ] Create the shared PostgreSQL database (Supabase or Neon free tier), put `DATABASE_URL` in each `.env`
- [ ] Get an LLM API key, set a spending limit, put it in `.env` as `LLM_API_KEY` (never commit `.env`)
- [ ] Set `CONTACT_EMAIL` in `.env` (used in the User-Agent for Wikimedia and others)
- [ ] Send Global Voices a short note via their contact form (student hackathon, text only, full attribution)
- [ ] All three read `docs/api.md` together (15 min) and agree on it — this is the Stage 0 gate

## Git workflow

- One branch per person: `content/...`, `backend/...`, `frontend/...`. Merge to `main` through a pull request.
- Small commits, merge at least every 4 hours at the check-in.
- Never commit `.env` or `data/raw/`. Commit `data/readings.jsonl` once it is cleaned.
- If you change a JSON shape, update `docs/api.md` **in the same pull request**.

## Licensing rules (do not skip)

- Every reading must keep `source_url`, `license` and `attribution`; the UI shows them on the reading page.
- Text only: drop images, captions and embedded media from all sources.
- Simple English Wikipedia CC BY-SA 4.0 · Frontiers for Young Minds CC BY 4.0 · Global Voices CC BY 3.0
  (Global Voices: attribution at the top, say that changes were made).
