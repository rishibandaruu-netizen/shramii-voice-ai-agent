"""Persistence: Postgres for structured bookings, Mongo for transcripts/logs.

Why split (README explains fully):
  * Postgres — customers/visits/technicians/waiting list/schedule are
    relational and need constraints, above all UNIQUE(technician, slot)
    so a slot can never be double-booked.
  * MongoDB — call transcripts, extracted JSON and decision logs are
    document-shaped and change shape as prompts evolve; no joins needed.

Demo fallbacks so it runs with zero setup: SQLite (same UNIQUE constraint)
instead of Postgres, and a JSON file instead of Mongo. Set DATABASE_URL /
MONGO_URI in .env to use the real databases (schema in db/schema.sql).
"""
import json
import os
import sqlite3

BASE = os.path.join(os.path.dirname(__file__), "..", "results")
os.makedirs(BASE, exist_ok=True)


class BookingDB:
    """Postgres in production; SQLite with identical constraints in demo."""

    def __init__(self, path=None):
        self.conn = sqlite3.connect(path or os.path.join(BASE, "demo.db"))
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS technicians(id TEXT PRIMARY KEY, name TEXT);
            CREATE TABLE IF NOT EXISTS customers(id TEXT PRIMARY KEY, name TEXT, opt_out INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS visits(id TEXT PRIMARY KEY, customer_id TEXT, appliance TEXT,
                technician_id TEXT, slot TEXT, status TEXT);
            CREATE TABLE IF NOT EXISTS waiting_list(customer_id TEXT PRIMARY KEY, appliance TEXT, priority INTEGER);
            CREATE TABLE IF NOT EXISTS call_responses(id INTEGER PRIMARY KEY AUTOINCREMENT,
                visit_id TEXT, key_pressed TEXT, status TEXT, transcript TEXT);
            CREATE TABLE IF NOT EXISTS final_schedule(technician_id TEXT, slot TEXT, visit_id TEXT,
                customer TEXT, reason TEXT, UNIQUE(technician_id, slot));
        """)

    def save_call_response(self, state):
        self.conn.execute(
            "INSERT INTO call_responses(visit_id,key_pressed,status,transcript) VALUES(?,?,?,?)",
            (state["visit_id"], state.get("key_pressed"), state.get("call_status"),
             state.get("transcript", "")))
        if state.get("opt_out"):
            self.conn.execute("INSERT OR REPLACE INTO customers(id,name,opt_out) VALUES(?,?,1)",
                              (state["customer_id"], state["customer_name"]))
        self.conn.commit()

    def save_schedule(self, schedule_by_tech):
        self.conn.execute("DELETE FROM final_schedule")
        for tech, entries in schedule_by_tech.items():
            for e in entries:
                # UNIQUE(technician_id, slot) raises sqlite3.IntegrityError
                # on a double booking — same guarantee as Postgres.
                self.conn.execute(
                    "INSERT INTO final_schedule VALUES(?,?,?,?,?)",
                    (tech, e["slot"], e["visit_id"], e["customer"], e["reason"]))
        self.conn.commit()

    def schedule_by_technician(self):
        """Demo query (Postgres version in db/queries.sql)."""
        return self.conn.execute(
            "SELECT technician_id, slot, customer, visit_id, reason "
            "FROM final_schedule ORDER BY technician_id, slot").fetchall()


class TranscriptStore:
    """MongoDB in production; JSON file with same document shape in demo."""

    def __init__(self, path=None):
        self.path = path or os.path.join(BASE, "transcripts.json")
        self.docs = json.load(open(self.path)) if os.path.exists(self.path) else []

    def save(self, state):
        doc = {"visit_id": state["visit_id"], "customer_id": state["customer_id"],
               "transcript": state.get("transcript", ""),
               "extracted_json": state.get("details"),
               "call_status": state.get("call_status"),
               "human_handoff": bool(state.get("human_handoff")),
               "handoff_reason": state.get("handoff_reason"),
               "decision_reason": state.get("decision_reason")}
        self.docs.append(doc)
        json.dump(self.docs, open(self.path, "w"), indent=2)
        return doc

    def human_cases(self):
        """Demo equivalent of db.find({human_handoff: true}) — see db/mongo_queries.js."""
        return [d for d in self.docs if d["human_handoff"]]
