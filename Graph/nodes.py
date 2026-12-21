"""Graph nodes. Each node is `state -> partial update` and appends trace events (with latency).

Nodes are created by `make_nodes(deps)` so the same code runs with OpenAI, Groq or the mock LLM,
and with any vector store - this keeps the graph testable and the UI/evaluation decoupled.
"""
from __future__ import annotations

import functools
import json
import time
from dataclasses import dataclass
from typing import Any, Callable

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import interrupt

from .. import prompts as P
from ..catalog import Catalog
from ..config import Settings
from ..ingestion.index import place_to_document
from ..llm import structured
from ..tools.itinerary_checks import ItineraryChecker
from .schemas import AnswerGrade, DocGrades, Itinerary, PlaceIds, RewrittenQuery, RouteDecision, TripRequirements


@dataclass
class Deps:
    settings: Settings
    llm: Any                 # deterministic model: routing, grading, extraction
    creative_llm: Any        # answers, itineraries
    vectorstore: Any
    catalog: Catalog
    lora_router: Any = None  # optional PEFT router with .predict(text) -> (label, confidence)

    @property
    def checker(self) -> ItineraryChecker:
        return ItineraryChecker(self.catalog, self.settings)


# ---------------------------------------------------------------- helpers
def traced(name: str):
    """Stamp a node's trace events with its name and latency in ms."""
    def deco(fn: Callable):
        @functools.wraps(fn)
        def wrapper(state):
            t0 = time.perf_counter()
            out = fn(state) or {}
            ms = round((time.perf_counter() - t0) * 1000)
            events = out.get("trace") or [{"node": name, "detail": ""}]
            out["trace"] = [{**e, "node": e.get("node", name), "ms": ms} for e in events]
            return out
        return wrapper
    return deco


def history(state, n: int = 6):
    return state.get("messages", [])[:-1][-n:]


def format_docs(docs) -> str:
    return "\n\n".join(f"[{i + 1}] (source: {d.metadata.get('source')})\n{d.page_content}" for i, d in enumerate(docs))


def heuristic_complexity(q: str) -> str:
    multi = sum(w in q.lower() for w in [" and ", " vs", "compare", " or ", "versus", "both"])
    return "complex" if multi or len(q.split()) > 25 else "simple"


def normalise_requirements(req: dict) -> dict:
    """Free models often send null instead of [] / defaults."""
    req["interests"] = [i.lower() for i in (req.get("interests") or [])]
    req["must_see_cities"] = req.get("must_see_cities") or []
    req["start_city"] = req.get("start_city") or "Cairo"
    req["travelers"] = req.get("travelers") or 1
    return req


def trip_query(req: dict) -> str:
    cities = ", ".join(req.get("must_see_cities") or []) or "Cairo Luxor Aswan"
    return (f"{req.get('days')} day Egypt itinerary {cities} {' '.join(req.get('interests') or [])} "
            f"{req.get('travel_style') or ''} budget travel times planning rules")


# ---------------------------------------------------------------- nodes
def budget_rule(req: dict, cat) -> str:
    """Tell the planner the cheapest style that fits and roughly how much is left for tickets."""
    budget, days = req.get("budget_usd"), req.get("days") or 1
    if not budget:
        return "No budget given: choose a sensible mid-range plan."
    rates = cat.daily_cost_usd
    style = next((st for st in ("luxury", "mid", "budget") if st == (req.get("travel_style") or "mid")), "mid")
    order = ["luxury", "mid", "budget"]
    for st in order[order.index(style):]:
        if rates[st] * days <= budget * 0.85:
            style = st
            break
    else:
        style = "budget"
    left = budget - rates[style] * days
    if left <= 0:
        return (f"The budget ({budget:.0f} USD) is very tight: plan in budget style and prefer FREE sights "
                "(markets, old streets, mosques, viewpoints) over paid tickets; avoid flights.")
    return (f"Budget: {budget:.0f} USD per person in total. Plan in {style} style ({rates[style]} USD/day); about "
            f"{left:.0f} USD is left for tickets and transfers, so prefer cheaper sights and trains/buses over flights.")


def make_nodes(deps: Deps) -> dict[str, Callable]:
    s, cat = deps.settings, deps.catalog

    @traced("router")
    def router(state):
        q = state["question"]
        follow_up = len(state.get("messages", [])) > 1 and len(q.split()) < 6
        if s.router_backend == "hybrid" and deps.lora_router is not None and not follow_up:
            label, conf = deps.lora_router.predict(q)
            if conf >= s.lora_confidence:
                cx = heuristic_complexity(q)
                return {"intent": label, "complexity": cx, "router_backend": "lora",
                        "route_reason": f"LoRA adapter ({conf:.2f} confidence)",
                        "trace": [{"node": "router", "detail": f"LoRA -> {label} ({conf:.2f}), {cx}",
                                   "intent": label, "backend": "lora"}]}
        d = structured(RouteDecision, deps.llm).invoke(P.ROUTER.format_messages(history=history(state), question=q))
        return {"intent": d.intent, "complexity": d.complexity, "route_reason": d.reason, "router_backend": "llm",
                "trace": [{"node": "router", "detail": f"LLM -> {d.intent}, {d.complexity}: {d.reason}",
                           "intent": d.intent, "backend": "llm"}]}

    @traced("general_chat")
    def general_chat(state):
        msg = deps.creative_llm.invoke(P.GENERAL.format_messages(history=history(state), question=state["question"]))
        return {"answer": msg.content, "trace": [{"node": "general_chat", "detail": "small talk, no retrieval"}]}

    @traced("out_of_scope")
    def out_of_scope(state):
        msg = deps.llm.invoke(P.OUT_OF_SCOPE.format_messages(question=state["question"]))
        return {"answer": msg.content, "trace": [{"node": "out_of_scope", "detail": "declined politely"}]}

    @traced("facts_lookup")
    def facts_lookup(state):
        res = structured(PlaceIds, deps.llm).invoke(P.FACTS_EXTRACT.format_messages(
            catalog=cat.catalog_text(with_details=False), history=history(state), question=state["question"]))
        ids = [i for i in (res.ids or []) if i in cat.places][:6]
        docs = [place_to_document(cat.places[i], s.egp_per_usd) for i in ids]
        return {"documents": docs, "relevant_count": len(docs),
                "trace": [{"node": "facts_lookup", "detail": f"catalog match: {ids or 'none -> fall back to vector search'}"}]}

    @traced("retrieve")
    def retrieve(state):
        attempt = state.get("retrieval_attempts", 0) + 1
        if state.get("search_query") and attempt > 1:
            query = state["search_query"]
        elif state.get("intent") == "trip_plan":
            query = trip_query(state.get("requirements") or {})
        else:
            query = state["question"]
        deep = state.get("complexity") == "complex" or state.get("intent") == "trip_plan"
        k = s.k_complex if deep else s.k_simple
        docs = deps.vectorstore.similarity_search(query, k=k)
        return {"documents": docs, "search_query": query, "retrieval_attempts": attempt,
                "trace": [{"node": "retrieve", "detail": f"attempt {attempt}, k={k}, query='{query[:90]}'",
                           "sources": [d.metadata.get("source") for d in docs]}]}

    @traced("grade_documents")
    def grade_documents(state):
        docs = state.get("documents") or []
        if not docs:
            return {"relevant_count": 0, "missing_info": "no documents",
                    "trace": [{"node": "grade_documents", "detail": "0 documents"}]}
        question = state["search_query"] if state.get("intent") == "trip_plan" else state["question"]
        g = structured(DocGrades, deps.llm).invoke(P.GRADE_DOCS.format_messages(question=question, chunks=format_docs(docs)))
        flags = ((g.relevant or []) + [False] * len(docs))[:len(docs)]
        kept = [d for d, ok in zip(docs, flags) if ok]
        missing = g.missing or ""
        return {"documents": kept, "relevant_count": len(kept), "missing_info": missing,
                "trace": [{"node": "grade_documents",
                           "detail": f"{len(kept)}/{len(docs)} relevant (need {s.min_relevant_docs})"
                                     + (f"; missing: {missing}" if missing else "")}]}

    @traced("rewrite_query")
    def rewrite_query(state):
        r = structured(RewrittenQuery, deps.llm).invoke(P.REWRITE.format_messages(
            question=state["question"], query=state.get("search_query", ""),
            missing=state.get("missing_info") or state.get("answer_issue") or "relevant details"))
        return {"search_query": r.query, "trace": [{"node": "rewrite_query", "detail": f"new query: '{r.query}'"}]}

    @traced("generate_answer")
    def generate_answer(state):
        docs = state.get("documents") or []
        fb = (f"\nA previous draft was rejected by the checker: {state['answer_issue']}. Fix this."
              if state.get("answer_issue") else "")
        msg = deps.creative_llm.invoke(P.ANSWER.format_messages(
            feedback=fb, history=history(state), question=state["question"],
            context=format_docs(docs) if docs else "NO RELEVANT CONTEXT FOUND."))
        return {"answer": msg.content, "trace": [{"node": "generate_answer", "detail": f"answer from {len(docs)} chunks"}]}

    @traced("grade_answer")
    def grade_answer(state):
        g = structured(AnswerGrade, deps.llm).invoke(P.GRADE_ANSWER.format_messages(
            context=format_docs(state.get("documents") or []) or "EMPTY", question=state["question"],
            answer=state["answer"]))
        ok = g.grounded and g.answers_question
        issue = "" if ok else (g.issue or ("not grounded" if not g.grounded else "does not answer the question"))
        return {"answer_attempts": state.get("answer_attempts", 0) + 1, "answer_issue": issue,
                "answer_off_topic": not g.answers_question,
                "trace": [{"node": "grade_answer", "detail": f"grounded={g.grounded}, answers={g.answers_question}"
                           + (f" -> {issue}" if issue else ""), "grounded": g.grounded, "answers": g.answers_question}]}

    @traced("extract_requirements")
    def extract_requirements(state):
        req = structured(TripRequirements, deps.llm).invoke(P.EXTRACT_REQUIREMENTS.format_messages(
            egp_per_usd=int(s.egp_per_usd), history=state["messages"][-8:]))
        req = deps.checker.normalize({}, normalise_requirements(req.model_dump()))   # 'cairo' -> 'Cairo'
        missing = [f for f in ("days", "budget_usd") if not req.get(f)] + ([] if req["interests"] else ["interests"])
        detail = (f"days={req['days']}, budget={req['budget_usd']}, style={req['travel_style']}, "
                  f"interests={req['interests']}, cities={req['must_see_cities']}")
        if missing and state.get("clarification_rounds", 0) >= s.max_clarifications:
            req["days"] = req["days"] or 5
            req["interests"] = req["interests"] or ["history"]
            req["travel_style"] = req["travel_style"] or "mid"
            detail += f" | assumed defaults for {missing}"
            missing = []
        return {"requirements": {**req, "missing": missing},
                "trace": [{"node": "extract_requirements", "detail": detail + (f" | missing: {missing}" if missing else "")}]}

    @traced("prepare_clarification")
    def prepare_clarification(state):
        # LLM work lives here, NOT in the interrupt node: LangGraph re-runs an interrupted node from the top on resume
        q = deps.llm.invoke(P.CLARIFY.format_messages(
            question=state["question"], missing=", ".join(state["requirements"]["missing"]))).content
        return {"answer": q, "trace": [{"node": "prepare_clarification", "detail": q}]}

    @traced("ask_clarification")
    def ask_clarification(state):
        reply = interrupt({"type": "clarification", "question": state["answer"],          # HITL pause #1
                           "missing": state["requirements"]["missing"]})
        return {"messages": [AIMessage(state["answer"]), HumanMessage(str(reply))],
                "clarification_rounds": state.get("clarification_rounds", 0) + 1,
                "trace": [{"node": "ask_clarification", "detail": f"human replied: {reply}"}]}

    @traced("plan_itinerary")
    def plan_itinerary(state):
        req = state["requirements"]
        errors = [i for i in state.get("issues") or [] if i["severity"] == "error"]
        notes = ""
        if state.get("itinerary") and (errors or state.get("human_feedback")):
            prev = {k: v for k, v in state["itinerary"].items() if k != "cost"}
            notes = "Revise your previous draft:\n" + json.dumps(prev, ensure_ascii=False)
            if errors:
                notes += "\nThe validator found these problems - fix ALL of them:\n" + "\n".join(f"- {e['message']}" for e in errors)
            if state.get("human_feedback"):
                notes += f"\nThe traveller reviewed it and asked: {state['human_feedback']}"
        chosen = req.get("must_see_cities") or []
        arrive = req.get("start_city") or (chosen[0] if chosen else "Cairo")
        city_rule = (f"The traveller chose ONLY these destinations: {', '.join(chosen)}. Use ONLY sights from the catalog "
                     f"below (it lists only those destinations). Every base_city must be one of "
                     f"{', '.join(sorted(cat.area_of(chosen)))}; arriving in {arrive}. Do not add any other city or sight."
                     if chosen else "Pick the cities that best fit the interests and days.")
        itin = structured(Itinerary, deps.creative_llm).invoke(P.PLANNER.format_messages(
            days=req["days"], max_day_hours=int(s.max_day_hours), catalog=cat.catalog_text(cities=chosen or None),
            city_rule=city_rule, budget_rule=budget_rule(req, cat),
            transfers=cat.transfers_text(), context=format_docs(state.get("documents") or []),
            requirements=json.dumps({k: v for k, v in req.items() if k != "missing"}, ensure_ascii=False),
            revision_notes=notes))
        itin = itin.model_dump()
        for d in itin["days"]:
            d["place_ids"] = d.get("place_ids") or []
        revisions = state.get("plan_revisions", 0) + (1 if notes else 0)
        label = f"revision {revisions}" if notes else "first draft"
        return {"itinerary": itin, "plan_revisions": revisions,
                "trace": [{"node": "plan_itinerary",
                           "detail": f"{label}: {len(itin['days'])} days, cities {[d['base_city'] for d in itin['days']]}"}]}

    @traced("validate_itinerary")
    def validate_itinerary(state):
        itin = dict(state["itinerary"])
        fixes = deps.checker.auto_fix(itin, state["requirements"])      # mechanical fixes, no LLM call
        issues, cost = deps.checker.validate(itin, state["requirements"])
        itin["cost"] = cost
        n_err = sum(i["severity"] == "error" for i in issues)
        return {"itinerary": itin, "issues": issues,
                "trace": [{"node": "validate_itinerary",
                           "detail": f"{n_err} errors, {len(issues) - n_err} warnings, est. {cost['total_usd']} USD"
                           + (f" | auto-fixed: {'; '.join(fixes)}" if fixes else ""),
                           "errors": n_err, "issues": [i["message"] for i in issues]}]}

    @traced("render_itinerary")
    def render_itinerary(state):
        itin = state["itinerary"]
        plan = {k: v for k, v in itin.items() if k != "cost"}
        for d in plan.get("days", []):
            d["places"] = [cat.places[p]["name"] for p in d.get("place_ids") or [] if p in cat.places]
        msg = deps.creative_llm.invoke(P.RENDER_ITINERARY.format_messages(
            question=state["question"], cost=json.dumps(itin.get("cost")), itinerary=json.dumps(plan, ensure_ascii=False),
            warnings="\n".join(i["message"] for i in state.get("issues") or []) or "none"))
        return {"answer": msg.content, "trace": [{"node": "render_itinerary", "detail": "draft ready for human review"}]}

    @traced("human_review")
    def human_review(state):
        decision = interrupt({"type": "itinerary_review", "draft": state["answer"],               # HITL pause #2
                              "cost": state["itinerary"].get("cost"), "issues": state.get("issues") or [],
                              "itinerary": state["itinerary"], "options": ["approve", "revise", "reject"]})
        if isinstance(decision, dict):
            action, feedback = decision.get("action", "approve"), decision.get("feedback", "") or ""
        else:
            text = str(decision).strip()
            low = text.lower()
            action = ("approve" if low in {"approve", "approved", "ok", "okay", "yes", "looks good"} else
                      "reject" if low in {"reject", "no", "cancel", "discard"} else "revise")
            feedback = text if action == "revise" else ""
        status = {"approve": "approved", "reject": "rejected"}.get(action, "revision_requested")
        return {"review_status": status, "human_feedback": feedback,
                "plan_revisions": 0 if status == "revision_requested" else state.get("plan_revisions", 0),
                "trace": [{"node": "human_review", "detail": f"reviewer: {status}" + (f" - '{feedback}'" if feedback else "")}]}

    @traced("finalize")
    def finalize(state):
        answer = state.get("answer", "")
        if state.get("review_status") == "rejected":
            answer = ("Understood - I discarded that itinerary. Tell me what you would like to change "
                      "and I will plan a new one.")
        elif state.get("intent") in ("guide_qa", "facts_lookup") and state.get("answer_issue"):
            answer += "\n\n_Note: the quality checker could not fully verify this answer against the guides._"
        return {"answer": answer, "messages": [AIMessage(answer)],
                "trace": [{"node": "finalize", "detail": f"delivered ({state.get('intent')})"}]}

    return {fn.__name__: fn for fn in [
        router, general_chat, out_of_scope, facts_lookup, retrieve, grade_documents, rewrite_query,
        generate_answer, grade_answer, extract_requirements, prepare_clarification, ask_clarification,
        plan_itinerary, validate_itinerary, render_itinerary, human_review, finalize]}
