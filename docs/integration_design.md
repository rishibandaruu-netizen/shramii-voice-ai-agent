# Integration design (1 page, no code)

How this plugs into an existing booking platform.

```
Booking platform ──(1) nightly job: tomorrow's visits──▶ Agent service
Agent service ──(2) POST /calls (Twilio/Exotel)───────▶ Customer phone
Telephony ──────(3) webhook: key press / transcript───▶ Agent service (LangGraph)
Agent service ──(4) PATCH /visits/{id} status─────────▶ Booking platform
Agent service ──(5) webhook: human_handoff────────────▶ Ops dashboard / CRM
```

## APIs (agent service exposes)
| Endpoint | Purpose |
|---|---|
| `POST /confirmation-runs` | Platform sends tomorrow's visits (id, customer, phone, appliance, slot, technician). Returns run id. |
| `POST /webhooks/telephony` | Telephony provider posts key presses, call status (answered/no-answer), transcript. Signature-verified. |
| `GET /runs/{id}/schedule` | Decision agent's final schedule + human queue + reasons. |
| `POST /visits/{id}/human-decision` | Ops resolves a handoff; agent re-runs decision step only. |

## APIs (agent service calls on the platform)
- `GET /visits?date=tomorrow&status=booked` — fetch visits to confirm.
- `PATCH /visits/{id}` — status: confirmed / cancelled / reschedule / urgent.
- `POST /waiting-list/{id}/promote` — fill a freed slot (platform re-checks
  its own `UNIQUE(technician, slot)` before accepting).
- `POST /customers/{id}/opt-out` — suppress all future calls (test case 8).

## Webhooks we emit
`visit.confirmed`, `visit.cancelled`, `slot.freed`, `human.handoff`
(with reason), `customer.opt_out`. Each carries `visit_id`, `run_id`,
idempotency key; platform dedupes on that key.

## Database tables
Postgres: `technicians, customers(opt_out), visits, waiting_list,
call_responses, final_schedule UNIQUE(technician_id, slot_start)`
(see `db/schema.sql`). MongoDB: `call_transcripts` documents
(transcript, extracted JSON, decision log).

## Failure handling
- **No answer:** retry once after 2 h; second no-answer releases the slot
  to the waiting list and flags a human (test case 2).
- **Webhook lost / duplicate:** idempotency keys + telephony status polling
  reconcile; state is rebuilt from `call_responses`, never from memory.
- **LLM/RAG failure or low confidence:** fall back to rule parser; if still
  unclear, human handoff — never guess a slot or a price.
- **Double booking race:** DB unique constraint rejects the second write;
  decision agent re-plans with the next waiting-list customer.
- **Telephony outage:** run pauses, visits stay `booked`, ops alerted;
  no status is changed without a recorded call response.
- **Safety (burning smell/smoke):** immediate human callback task, visit
  not auto-confirmed (test case 6).
