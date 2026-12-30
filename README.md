# Voice AI Agent — Shramii AI/ML Intern Assignment

**Rishi Bandaru** · Text simulation (mock data only) · Deadline 30 Dec 2026

A home-appliance repair service has **10 visits tomorrow, 3 technicians and
a waiting list of 4**. This system calls each customer to confirm, collects
details, and builds tomorrow's schedule — so technicians don't reach locked
or unready homes.

## The 3 agents (LangGraph)
```
calling ──conditional routing──▶ detail   (confirm/reschedule: problem+landmark+slot → JSON)
        │                       ▶ rag      (question → FAQ/price list, or honest handoff)
        │                       ▶ human    (urgent / opt-out / repeated failure)
        └───────────────────────▶ end      (cancelled / wrong key / no answer: saved)
decision agent: confirmed keep slot · freed slots filled from waiting list
(priority + skill + preference) · unclear/urgent → human queue · one-line
reason for every choice.
```
- **Calling agent** (`app/calling_agent.py`) — "Press 1 confirm, 2 cancel,
  3 reschedule." Saves every response incl. wrong key and no-answer.
  Safety/opt-out/not-home words in the transcript override the key press.
- **Detail agent** (`app/detail_agent.py`) — Hindi/English free text →
  structured JSON. LangChain structured output when an API key is set;
  deterministic rule parser otherwise (same schema). Vague time is never
  guessed — it asks a clarification question.
- **Decision agent** (`app/decision_agent.py`) — builds the schedule,
  fills freed slots from the waiting list, sends unclear/urgent to humans.
- **RAG** (`app/rag.py`) — answers only from `data/faq.md` (FAQ + price
  list I wrote). Below-threshold or total-repair-cost questions return
  "I don't have that information" and hand off — prices are never invented.
- **Graph** (`app/graph.py`) — real LangGraph `StateGraph` with state,
  conditional routing and human handoff when `langgraph` is installed;
  an identical-routing fallback runner keeps demo/tests working offline.
- **LangSmith** — set `LANGSMITH_TRACING=true` + `LANGSMITH_API_KEY` in
  `.env`; LangGraph runs are traced automatically. Share 1 successful and
  1 failed trace (e.g. the urgent burning-smell run) in the submission mail.

## Why two databases?
| DB | Stores | Why there |
|---|---|---|
| **PostgreSQL** (`db/schema.sql`) | customers, visits, technicians, waiting list, call responses, final schedule | Relational data with integrity rules. `UNIQUE(technician_id, slot_start)` on `final_schedule` makes double-booking impossible even under concurrent writes. |
| **MongoDB** (`db/mongo_queries.js`) | call transcripts, extracted JSON, agent decision logs | Document-shaped, schema evolves with prompts; queried by flags like `human_handoff`, no joins needed. |

Demo runs with zero setup: SQLite (same UNIQUE constraint) + JSON file
(same document shape). Set `DATABASE_URL` / `MONGO_URI` for the real DBs.
Demo queries: schedule by technician (`db/queries.sql`), human cases
(`db/mongo_queries.js`) — both printed by `python -m app.main`.

## Setup & run
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # optional; demo/tests need stdlib only
cp .env.example .env                   # add keys for LLM + LangSmith path
python -m app.main                     # 10 simulated calls -> schedule + human queue
python -m unittest discover -s tests -v  # the 8 test cases
```

## The 8 test cases (`tests/test_cases.py`, results in `results/`)
1. **Presses 7** → wrong key saved, options repeated; again → human.
2. **No answer** → saved, retry once after 2 h; second no-answer releases
   the slot to the waiting list + human review.
3. **Presses 1, then "I will not be home"** → treated as cancellation, slot freed.
4. **"Come sometime after lunch, maybe"** → vague; clarification asked, no slot guessed.
5. **Asks for a full slot** → alternatives offered / waiting list, no double booking.
6. **Burning smell** → urgent: safety message (switch off/unplug if safe), immediate human.
7. **"How much will the repair cost?"** → not in FAQ; says so, human answers. No invented price.
8. **"Do not call me again"** → opt-out saved (`customers.opt_out`), no more calls, human review.

## Also included
- `data/finetune_samples.jsonl` — 10 Hindi/English → JSON samples (no training).
- `docs/flow_diagram.mmd` — flow diagram (Mermaid; render at mermaid.live).
- `docs/integration_design.md` — 1-page integration design: APIs, webhooks,
  tables, failure handling.
- `results/test_case_results.md` — actual test + demo output.

## Submission checklist
- [x] Code repo + README + setup steps
- [ ] 3-minute demo video (record `python -m app.main` + tests, narrate flow)
- [ ] 2 LangSmith traces (1 success, 1 failed) — needs LangSmith key
- [x] Flow diagram + integration design page
- [x] 8 test cases results
- [x] JSONL samples (10)
- [ ] Reply to assignment mail with repo link + video + traces + full name

## Review talking points (20 min)
State = one dict per call, nodes return only changed fields. Routing =
`route_after_calling` (human > question/RAG > detail > end). Human handoff
on urgent/opt-out/repeated failure/RAG miss. Double-booking stopped by
schedule dict key in code **and** UNIQUE constraint in DB. RAG miss = honest
"I don't know" + handoff. Postgres = constraints/relations; Mongo =
flexible documents/logs.
