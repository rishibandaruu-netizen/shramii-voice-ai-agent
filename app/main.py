"""Text-simulation demo: run all 10 confirmation calls, build schedule,
persist to DBs, print everything the demo video needs to show.

Run:  python -m app.main
With LANGSMITH_TRACING=true + LANGSMITH_API_KEY set, LangGraph runs are
traced in LangSmith automatically (share 1 success + 1 failed trace).
"""
import json

from .db import BookingDB, TranscriptStore
from .decision_agent import build_schedule
from .graph import run_call
from .mock_data import VISITS, WAITING_LIST

# Simulated customer behaviour for the 10 visits (mock).
SIMULATION = {
    "V1":  {"key_pressed": "1", "transcript": "Fridge not cooling, near Madhapur metro station, 9 am is fine"},
    "V2":  {"key_pressed": "1", "transcript": "Washing machine spin nahi ho raha, near Kondapur bus stop, 11 am"},
    "V3":  {"key_pressed": "2", "transcript": ""},                                   # cancel -> frees T1 14:00
    "V4":  {"key_pressed": "1", "transcript": "AC not cooling, opposite Hitech City metro, 9 am"},
    "V5":  {"key_pressed": "7", "transcript": ""},                                   # wrong key
    "V6":  {"answered": False, "attempts": 2, "key_pressed": None, "transcript": ""},# no answer x2 -> frees T2 14:00
    "V7":  {"key_pressed": "1", "transcript": "TV no power, near Begumpet flyover, 9 am"},
    "V8":  {"key_pressed": "3", "transcript": "Come sometime after lunch, maybe"},   # vague -> clarification
    "V9":  {"key_pressed": "1", "transcript": "There is a burning smell from the AC"},# urgent -> human
    "V10": {"key_pressed": "1", "transcript": "Geyser garam nahi ho raha, near Uppal stadium, 4 pm"},
}


def main():
    db, store = BookingDB(), TranscriptStore()
    outcomes = {}
    print("=== Confirmation calls ===")
    for v in VISITS:
        state = {**v, "answered": True, "attempts": 1, **SIMULATION[v["visit_id"]]}
        out = run_call(state)
        outcomes[v["visit_id"]] = out
        db.save_call_response(out)
        store.save(out)
        print(f"{v['visit_id']} {v['customer_name']:<14} -> {out['call_status']:<12} {out.get('agent_reply','')[:90]}")
        if out.get("details"):
            print(f"     details JSON: {json.dumps(out['details'])}")

    result = build_schedule(VISITS, outcomes, WAITING_LIST)
    db.save_schedule(result["schedule_by_technician"])

    print("\n=== Tomorrow's schedule (SQL: schedule by technician) ===")
    for tech, slot, customer, visit, reason in db.schedule_by_technician():
        print(f"{tech} {slot}  {customer:<14} ({visit}) — {reason}")

    print("\n=== Human queue (Mongo query: human_handoff = true) ===")
    for d in store.human_cases():
        print(f"{d['visit_id']}: {d['handoff_reason']}")
    for h in result["human_queue"]:
        print(f"{h['visit_id']} {h['customer']}: {h['reason']}")

    print("\n=== Still waiting ===")
    for w in result["still_waiting"]:
        print(f"{w['customer_name']}: {w['reason']}")


if __name__ == "__main__":
    main()
