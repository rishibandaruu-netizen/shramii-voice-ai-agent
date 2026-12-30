"""LangGraph wiring: calling -> (detail | rag | human) with conditional routing.

If langgraph is installed we build a real StateGraph (LangSmith traces it
automatically when LANGSMITH_TRACING=true). If not, a tiny fallback runner
executes the SAME nodes and SAME routing function, so tests/demo run offline.
The routing logic — the part to explain in review — is `route_after_calling`.
"""
from .calling_agent import calling_agent
from .detail_agent import detail_agent
from .rag import rag_agent
from .state import CallState

QUESTION_WORDS = ["how much", "cost", "price", "charge", "kitna", "warranty",
                  "timing", "hours", "payment", "areas", "cover"]


def route_after_calling(state: dict) -> str:
    """Conditional edge: where does this call go next?"""
    if state.get("human_handoff"):
        return "human"                       # urgent / opt-out / repeated failure
    text = (state.get("transcript") or "").lower()
    if any(w in text for w in QUESTION_WORDS) and state.get("key_pressed") is None:
        return "rag"                         # customer asked a question
    if state.get("call_status") in ("confirmed", "reschedule"):
        return "detail"                      # collect problem/landmark/slot
    return "end"                             # cancelled / wrong key / no answer: saved, done


def human_node(state: dict) -> dict:
    return {"decision_reason": state.get("decision_reason")
            or f"Sent to human: {state.get('handoff_reason', 'unclear case')}"}


def build_graph():
    """Real LangGraph graph (requires `pip install langgraph`)."""
    from langgraph.graph import END, StateGraph

    g = StateGraph(CallState)
    g.add_node("calling", calling_agent)
    g.add_node("detail", detail_agent)
    g.add_node("rag", rag_agent)
    g.add_node("human", human_node)
    g.set_entry_point("calling")
    g.add_conditional_edges("calling", route_after_calling,
                            {"detail": "detail", "rag": "rag", "human": "human", "end": END})
    g.add_edge("detail", END)
    g.add_edge("rag", END)
    g.add_edge("human", END)
    return g.compile()


def run_call(state: dict) -> dict:
    """Run one call through the graph; returns final merged state."""
    try:
        return dict(build_graph().invoke(state))
    except ImportError:
        merged = {**state, **calling_agent(state)}
        nxt = route_after_calling(merged)
        node = {"detail": detail_agent, "rag": rag_agent, "human": human_node}.get(nxt)
        if node:
            merged.update(node(merged))
        return merged
