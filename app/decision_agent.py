"""Agent 3 — Decision agent.

Builds tomorrow's technician schedule from all call outcomes:
  * confirmed visits keep their technician + slot
  * freed slots (cancel / no-answer after retries) are filled from the
    waiting list, priority order, only if the technician has the skill
    and the slot matches the customer's preference
  * unclear / urgent / opt-out cases go to the human queue
  * every choice gets a one-line reason

Double-booking guard: schedule is keyed by (technician_id, slot) and a
second assignment to the same key raises. In Postgres the same rule is a
UNIQUE(technician_id, slot_start) constraint (db/schema.sql), so even two
concurrent writers cannot double-book.
"""
from .mock_data import TECHNICIANS


def build_schedule(visits: list, outcomes: dict, waiting_list: list) -> dict:
    """outcomes: visit_id -> final CallState. Returns schedule + human queue."""
    tech_skills = {t["id"]: set(t["skills"]) for t in TECHNICIANS}
    schedule = {}          # (technician_id, slot) -> entry   <-- unique key
    human_queue, freed = [], []

    def assign(tech, slot, entry):
        key = (tech, slot)
        if key in schedule:
            raise ValueError(f"Double booking blocked: {tech} already booked at {slot}")
        schedule[key] = entry

    for v in visits:
        o = outcomes.get(v["visit_id"], {})
        status = o.get("call_status", "no_answer")
        if o.get("human_handoff"):
            human_queue.append({"visit_id": v["visit_id"], "customer": v["customer_name"],
                                "reason": o.get("handoff_reason", "Needs human review.")})
        if status == "confirmed" and not o.get("needs_clarification"):
            assign(v["technician_id"], v["slot"], {
                "visit_id": v["visit_id"], "customer": v["customer_name"],
                "appliance": v["appliance"], "area": v["area"],
                "reason": "Customer confirmed; original technician and slot kept."})
        elif status in ("cancelled",) or o.get("freed_slot"):
            freed.append((v["technician_id"], v["slot"]))
        elif status == "reschedule" or o.get("needs_clarification"):
            human_queue.append({"visit_id": v["visit_id"], "customer": v["customer_name"],
                                "reason": o.get("decision_reason", "Reschedule/clarification pending.")})
            freed.append((v["technician_id"], v["slot"]))  # old slot released
        # wrong_key / no_answer (retry pending): slot held, not freed yet

    # Fill freed slots from waiting list, priority first.
    remaining_waitlist = []
    for w in sorted(waiting_list, key=lambda x: x["priority"]):
        placed = False
        for tech, slot in list(freed):
            if slot in w["preferred_slots"] and w["appliance"] in tech_skills[tech]:
                assign(tech, slot, {
                    "visit_id": f"WL-{w['customer_id']}", "customer": w["customer_name"],
                    "appliance": w["appliance"], "area": w["area"],
                    "reason": f"Waiting-list priority {w['priority']}; freed {slot} slot matches preference and technician skill."})
                freed.remove((tech, slot))
                placed = True
                break
        if not placed:
            remaining_waitlist.append({**w, "reason": "No freed slot matched preference/skill; stays on waiting list."})

    by_tech = {}
    for (tech, slot), entry in sorted(schedule.items()):
        by_tech.setdefault(tech, []).append({"slot": slot, **entry})
    return {"schedule_by_technician": by_tech, "human_queue": human_queue,
            "unfilled_freed_slots": [{"technician_id": t, "slot": s} for t, s in freed],
            "still_waiting": remaining_waitlist}


def check_requested_slot(state: dict, taken: set) -> dict:
    """Test case 5: customer asks for a slot that is already full."""
    slot = (state.get("details") or {}).get("preferred_slot") or state.get("requested_slot")
    if slot and slot in taken:
        alternatives = [s for s in ["09:00", "11:00", "14:00", "16:00"] if s not in taken]
        return {"human_handoff": False, "needs_clarification": True,
                "clarification_question": f"{slot} is full. Available slots: {', '.join(alternatives) or 'none — waiting list'}.",
                "agent_reply": (f"Sorry, {slot} is already full. "
                                + (f"You can pick {', '.join(alternatives)}." if alternatives
                                   else "Shall I add you to the waiting list?")),
                "decision_reason": f"Requested slot {slot} full; offered alternatives/waiting list, no double booking."}
    return {}
