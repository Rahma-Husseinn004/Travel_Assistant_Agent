"""Graph state: the single source of truth, persisted by the checkpointer after every step."""
from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.documents import Document
from langchain_core.messages import AnyMessage, HumanMessage
from langgraph.graph.message import add_messages


def trace_reducer(old: list | None, new: list | None) -> list:
    """Append trace events; an event from node 'user' starts a fresh per-turn trace."""
    if new and new[0].get("node") == "user":
        return list(new)
    return (old or []) + (new or [])


class AgentState(TypedDict, total=False):
    # conversation memory
    messages: Annotated[list[AnyMessage], add_messages]
    question: str
    # routing
    intent: str
    complexity: str
    route_reason: str
    router_backend: str
    # retrieval + self-correction
    search_query: str
    documents: list[Document]
    relevant_count: int
    missing_info: str
    retrieval_attempts: int
    answer_attempts: int
    answer_issue: str
    answer_off_topic: bool
    # trip planning
    requirements: dict
    clarification_rounds: int
    itinerary: dict
    issues: list[dict]
    plan_revisions: int
    human_feedback: str
    review_status: str
    # output + observability (rendered by the UI, used by the evaluation)
    answer: str
    trace: Annotated[list[dict], trace_reducer]


def new_turn(text: str) -> dict:
    """Graph input for a fresh user turn: append the message and reset all per-turn fields."""
    return {"messages": [HumanMessage(text)], "question": text, "documents": [], "search_query": "",
            "retrieval_attempts": 0, "answer_attempts": 0, "answer_issue": "", "answer_off_topic": False,
            "plan_revisions": 0, "clarification_rounds": 0, "issues": [], "itinerary": {}, "requirements": {},
            "human_feedback": "", "review_status": "", "answer": "", "missing_info": "", "relevant_count": 0,
            "trace": [{"node": "user", "detail": text}]}
