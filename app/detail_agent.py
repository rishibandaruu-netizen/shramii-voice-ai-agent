"""Agent 2 — Detail agent.

Follow-up for confirm/reschedule customers: appliance problem, address
landmark, preferred time slot. Free text (Hindi/English) -> structured JSON.

Two extraction paths, same output schema:
  * If OPENAI_API_KEY / GOOGLE_API_KEY is set and langchain is installed,
    a LangChain chat model with structured output does the extraction
    (prompt in EXTRACT_PROMPT).
  * Otherwise a deterministic rule parser runs, so the demo and tests work
    offline and every field can be explained in the review.
Either way, vague time ("sometime after lunch, maybe") is NEVER guessed:
it returns needs_clarification=True and asks one question.
"""
import os
import re

EXTRACT_PROMPT = """Extract repair-visit details from the customer reply (Hindi or English).
Return JSON with keys: appliance, problem, landmark, preferred_slot, time_confidence.
preferred_slot must be one of 09:00, 11:00, 14:00, 16:00 or null.
If the time is vague (maybe / sometime / after lunch), set preferred_slot=null
and time_confidence="vague". Never guess a slot the customer did not state.
Customer reply: {text}"""

APPLIANCES = {
    "fridge": ["fridge", "refrigerator"],
    "washing_machine": ["washing machine", "kapde dhone"],
    "ac": ["ac", "air conditioner", "air-conditioner"],
    "geyser": ["geyser", "water heater"],
    "microwave": ["microwave", "oven"],
    "tv": ["tv", "television"],
}
PROBLEMS = ["not cooling", "thanda nahi", "not working", "chal nahi raha", "leaking",
            "paani leak", "noise", "awaaz", "not heating", "garam nahi", "no power",
            "band ho gaya", "smell", "boo", "door", "spin nahi", "paani nahi"]
VAGUE_WORDS = ["maybe", "sometime", "some time", "after lunch", "shayad", "kabhi",
               "dekhte hain", "around", "approx"]
SLOT_WORDS = {  # only unambiguous words map to a slot
    "09:00": ["9 am", "9am", "9 baje subah", "morning 9"],
    "11:00": ["11 am", "11am", "11 baje"],
    "14:00": ["2 pm", "2pm", "2 baje dopahar", "14:00"],
    "16:00": ["4 pm", "4pm", "4 baje shaam", "16:00", "evening 4"],
}


def _rule_extract(text: str, booked_appliance: str) -> dict:
    t = text.lower()
    appliance = booked_appliance
    for name, words in APPLIANCES.items():
        if any(re.search(rf"\b{re.escape(w)}\b", t) for w in words):
            appliance = name
            break
    problem = next((p for p in PROBLEMS if p in t), None)
    m = re.search(r"(?:near|paas|ke samne|opposite)\s+([a-z0-9 ]{3,40})", t)
    landmark = m.group(1).strip().rstrip(".") if m else None

    slot, confidence = None, "none"
    for s, words in SLOT_WORDS.items():
        if any(w in t for w in words):
            slot, confidence = s, "exact"
            break
    if slot is None and any(w in t for w in VAGUE_WORDS):
        confidence = "vague"          # do not guess a slot from vague words
    return {"appliance": appliance, "problem": problem, "landmark": landmark,
            "preferred_slot": slot, "time_confidence": confidence,
            "raw_text": text}


def _llm_extract(text: str):  # pragma: no cover - needs API key
    """LangChain structured-output path, used only when a key is configured."""
    from langchain_core.prompts import ChatPromptTemplate
    from pydantic import BaseModel

    class Details(BaseModel):
        appliance: str
        problem: str | None
        landmark: str | None
        preferred_slot: str | None
        time_confidence: str

    if os.getenv("OPENAI_API_KEY"):
        from langchain_openai import ChatOpenAI
        model = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    else:
        from langchain_google_genai import ChatGoogleGenerativeAI
        model = ChatGoogleGenerativeAI(model="gemini-2.0-flash", temperature=0)
    chain = ChatPromptTemplate.from_template(EXTRACT_PROMPT) | model.with_structured_output(Details)
    out = chain.invoke({"text": text}).model_dump()
    out["raw_text"] = text
    return out


def detail_agent(state: dict) -> dict:
    text = state.get("transcript") or ""
    if (os.getenv("OPENAI_API_KEY") or os.getenv("GOOGLE_API_KEY")):
        try:
            details = _llm_extract(text)
        except Exception:
            details = _rule_extract(text, state.get("appliance", ""))
    else:
        details = _rule_extract(text, state.get("appliance", ""))

    # Requested slot (test case 5) may come as structured input, not text.
    if state.get("requested_slot"):
        details["preferred_slot"] = state["requested_slot"]
        details["time_confidence"] = "exact"

    if details["time_confidence"] == "vague":
        return {"details": details, "needs_clarification": True,
                "clarification_question": ("To confirm the technician, please pick one slot: "
                                           "09:00, 11:00, 14:00 or 16:00?"),
                "agent_reply": "I want to note the exact time. Which slot suits you: 09:00, 11:00, 14:00 or 16:00?",
                "decision_reason": "Vague time given; asked clarification instead of guessing a slot."}
    return {"details": details, "needs_clarification": False}
