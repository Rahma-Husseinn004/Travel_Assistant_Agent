"""Conditional edges. Each returns the name of the next node; every loop is bounded by a counter."""
from __future__ import annotations

from ..config import Settings


def make_edges(s: Settings) -> dict:
    def route_by_intent(state) -> str:
        return {"guide_qa": "retrieve", "facts_lookup": "facts_lookup", "trip_plan": "extract_requirements",
                "general_chat": "general_chat", "out_of_scope": "out_of_scope"}.get(state.get("intent"), "retrieve")

    def after_facts_lookup(state) -> str:
        return "generate_answer" if state.get("documents") else "retrieve"   # no catalog hit -> vector search

    def after_requirements(state) -> str:
        return "prepare_clarification" if (state.get("requirements") or {}).get("missing") else "retrieve"

    def after_grading(state) -> str:
        """Evaluator gate of the retrieval self-correction loop."""
        enough = state.get("relevant_count", 0) >= s.min_relevant_docs
        if not enough and state.get("retrieval_attempts", 0) <= s.max_retrieval_retries:
            return "rewrite_query"
        return "plan_itinerary" if state.get("intent") == "trip_plan" else "generate_answer"

    def after_answer_grade(state) -> str:
        if not state.get("answer_issue") or state.get("answer_attempts", 0) > s.max_answer_retries:
            return "finalize"
        if state.get("answer_off_topic") and state.get("retrieval_attempts", 0) <= s.max_retrieval_retries:
            return "rewrite_query"      # off-topic -> better context
        return "generate_answer"        # unsupported claims -> regenerate

    def after_validation(state) -> str:
        """Evaluator gate of the itinerary repair loop."""
        unfixable = {"budget_impossible"}            # only the traveller can fix this (more money or fewer days)
        has_errors = any(i["severity"] == "error" and i["type"] not in unfixable for i in state.get("issues") or [])
        if has_errors and state.get("plan_revisions", 0) < s.max_plan_revisions:
            return "plan_itinerary"
        return "render_itinerary"

    def after_review(state) -> str:
        return "plan_itinerary" if state.get("review_status") == "revision_requested" else "finalize"

    return {f.__name__: f for f in [route_by_intent, after_facts_lookup, after_requirements, after_grading,
                                     after_answer_grade, after_validation, after_review]}
