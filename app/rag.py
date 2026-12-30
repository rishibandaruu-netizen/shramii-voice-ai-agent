"""RAG over data/faq.md (FAQ + price list we wrote).

Retrieval: FAQ is split into sections; a small TF-IDF-style keyword score
picks the best section. If the best score is below threshold, we return
found=False and the graph hands off to a human — the agent must say it does
not know instead of inventing a price (test case 7).

Swap-in note for review: with LangChain + an embedding model, replace
`retrieve()` with a vector store (e.g. FAISS/Chroma) over the same sections;
the found/not-found contract stays identical.
"""
import math
import os
import re
from collections import Counter

FAQ_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "faq.md")
THRESHOLD = 0.18
STOP = set("the a an is are do you i my me what how much will it to of for in on".split())


def _sections():
    with open(FAQ_PATH, encoding="utf-8") as f:
        text = f.read()
    parts = re.split(r"\n## ", text)
    out = []
    for p in parts[1:]:
        title, _, body = p.partition("\n")
        out.append({"title": title.strip(), "body": body.strip()})
    return out


def _tokens(s):
    return [w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP]


def retrieve(question: str) -> dict:
    q = Counter(_tokens(question))
    if not q:
        return {"found": False, "answer": None, "source": None, "score": 0.0}
    best, best_score = None, 0.0
    for sec in _sections():
        doc = Counter(_tokens(sec["title"] + " " + sec["body"]))
        dot = sum(q[w] * doc.get(w, 0) for w in q)
        norm = math.sqrt(sum(v * v for v in q.values())) * math.sqrt(sum(v * v for v in doc.values()) or 1)
        score = dot / norm if norm else 0.0
        if score > best_score:
            best, best_score = sec, score

    # Guard: total repair cost is never in the FAQ (only visit charge and
    # labour for named jobs). Do not present those as "the repair cost".
    ql = question.lower()
    if "repair cost" in ql or "total cost" in ql or "kitna lagega" in ql:
        return {"found": False, "answer": None, "source": None, "score": round(best_score, 3)}

    if best and best_score >= THRESHOLD:
        return {"found": True, "answer": best["body"], "source": best["title"],
                "score": round(best_score, 3)}
    return {"found": False, "answer": None, "source": None, "score": round(best_score, 3)}


def rag_agent(state: dict) -> dict:
    """Graph node: answer the customer's question, or hand off honestly."""
    result = retrieve(state.get("transcript") or "")
    if result["found"]:
        return {"rag_found": True, "rag_answer": result["answer"],
                "agent_reply": result["answer"],
                "decision_reason": f"Answered from FAQ section '{result['source']}'."}
    return {"rag_found": False, "rag_answer": None, "human_handoff": True,
            "handoff_reason": "Question not in FAQ/price list — human to answer, price not invented.",
            "agent_reply": "I don't have that information. A human agent will call you with the exact answer.",
            "decision_reason": "RAG found no reliable answer; passed to human instead of guessing."}
