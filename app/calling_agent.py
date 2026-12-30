"""Agent 1 — Calling agent.

Says: "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule."
Every response is saved, including no-answer and wrong key (the caller of
this node persists state to Postgres call_responses + Mongo transcript).

Safety / opt-out words in the transcript override the key press, because a
customer who pressed 1 and then says "actually I will not be home" or
"burning smell" must not stay confirmed.
"""
MAX_ATTEMPTS = 2  # retry policy: 2 no-answers -> release slot, human review

URGENT_WORDS = ["burning smell", "smoke", "sparks", "spark", "fire", "jalne ki boo",
                "dhuaan", "current lag", "electric shock"]
OPT_OUT_WORDS = ["do not call", "don't call", "stop calling", "call mat karo",
                 "phone mat karo", "remove my number"]
NOT_HOME_WORDS = ["will not be home", "won't be home", "not be home", "ghar par nahi",
                  "ghar pe nahi", "bahar ja raha", "bahar ja rahi"]


def calling_agent(state: dict) -> dict:
    text = (state.get("transcript") or "").lower()
    attempts = state.get("attempts", 1)

    # 1) Safety first — urgent beats everything, even a confirm key.
    if any(w in text for w in URGENT_WORDS):
        return {
            "call_status": "urgent",
            "human_handoff": True,
            "handoff_reason": "Urgent safety report (burning smell/smoke) — human must call back now.",
            "agent_reply": ("Please switch off the appliance and unplug it if it is safe to do so, "
                            "keep the room ventilated, and do not use it. A human agent will call "
                            "you back immediately."),
            "decision_reason": "Urgent safety case sent to human; visit not auto-confirmed.",
        }

    # 2) Opt-out — record it, never call again, human reviews the record.
    if any(w in text for w in OPT_OUT_WORDS):
        return {
            "call_status": "opt_out",
            "opt_out": True,
            "human_handoff": True,
            "handoff_reason": "Customer opted out of calls — suppress number, human to review booking.",
            "agent_reply": "Sorry for the disturbance. We will not call you again. Your number is removed from call lists.",
            "decision_reason": "Opt-out saved; no further calls; booking sent for human review.",
        }

    # 3) No answer — save it, apply retry policy.
    if not state.get("answered", True):
        if attempts >= MAX_ATTEMPTS:
            return {
                "call_status": "no_answer",
                "human_handoff": True,
                "handoff_reason": f"No answer after {attempts} attempts — release slot, human to decide.",
                "freed_slot": {"technician_id": state["technician_id"], "slot": state["slot"]},
                "agent_reply": "",
                "decision_reason": "No answer after max retries; slot released to waiting list.",
            }
        return {
            "call_status": "no_answer",
            "human_handoff": False,
            "agent_reply": "",
            "decision_reason": f"No answer (attempt {attempts}); retry once after 2 hours, slot held meanwhile.",
        }

    key = state.get("key_pressed")

    # 4) Pressed 1 but then says they won't be home -> cancel, free the slot.
    if key == "1" and any(w in text for w in NOT_HOME_WORDS):
        return {
            "call_status": "cancelled",
            "freed_slot": {"technician_id": state["technician_id"], "slot": state["slot"]},
            "agent_reply": "Understood, tomorrow's visit is cancelled. You can rebook anytime.",
            "decision_reason": "Confirmed then said not home; treated as cancellation, slot freed.",
        }

    if key == "1":
        return {"call_status": "confirmed",
                "agent_reply": f"Thank you, your visit tomorrow at {state['slot']} is confirmed."}
    if key == "2":
        return {"call_status": "cancelled",
                "freed_slot": {"technician_id": state["technician_id"], "slot": state["slot"]},
                "agent_reply": "Your visit is cancelled. Thank you for informing us.",
                "decision_reason": "Customer cancelled; slot freed for waiting list."}
    if key == "3":
        return {"call_status": "reschedule",
                "agent_reply": "Sure, please tell me your preferred time slot and the appliance problem."}

    # 5) Wrong key (e.g. 7) — save it, repeat options once, then escalate.
    if attempts >= MAX_ATTEMPTS:
        return {"call_status": "wrong_key", "human_handoff": True,
                "handoff_reason": f"Wrong key '{key}' pressed repeatedly — human to call.",
                "agent_reply": "Sorry, we could not understand. A human agent will call you.",
                "decision_reason": "Repeated wrong key; escalated to human."}
    return {"call_status": "wrong_key",
            "agent_reply": "Sorry, that is not a valid option. Press 1 to confirm, 2 to cancel, 3 to reschedule.",
            "decision_reason": f"Wrong key '{key}' saved; options repeated once."}
