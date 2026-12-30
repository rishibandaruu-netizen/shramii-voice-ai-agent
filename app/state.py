"""Shared graph state. One dict flows through all three agents.

Review point: state is the single source of truth for a call. Every node
reads what it needs and returns only the fields it changed (LangGraph merges
them). Nothing is hidden in globals, so a run can be replayed from state.
"""
from typing import Optional, TypedDict


class CallState(TypedDict, total=False):
    # inputs
    visit_id: str
    customer_id: str
    customer_name: str
    appliance: str
    slot: str                 # booked slot, e.g. "09:00"
    technician_id: str
    key_pressed: Optional[str]   # "1" | "2" | "3" | other | None
    transcript: str               # free text / speech-to-text, Hindi or English
    answered: bool
    attempts: int                 # call attempts so far (for retry policy)
    requested_slot: Optional[str] # slot customer asks for, if any

    # calling agent output
    call_status: str   # confirmed|cancelled|reschedule|wrong_key|no_answer|opt_out|urgent
    agent_reply: str

    # detail agent output (structured JSON)
    details: dict
    needs_clarification: bool
    clarification_question: str

    # RAG output
    rag_answer: Optional[str]
    rag_found: bool

    # decision / handoff
    human_handoff: bool
    handoff_reason: str
    freed_slot: Optional[dict]   # {"technician_id":..., "slot":...} if freed
    decision_reason: str
    opt_out: bool
