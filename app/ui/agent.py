"""Connects the pages to the LangGraph agent: one cached app, runs with live progress, a run log for Insights."""
from __future__ import annotations

import time
import uuid
from dataclasses import replace
from pathlib import Path

import streamlit as st

from egypt_travel.config import settings as base_settings
from egypt_travel.graph.builder import make_app
from egypt_travel.runner import TurnResult, pending_interrupt, run_turn

from .components import H, trace_html


@st.cache_resource(show_spinner="Loading the travel guides, the models and the agent graph (first start only)…")
def _app(router_backend: str):
    return make_app(replace(base_settings, router_backend=router_backend))


def adapter_available() -> bool:
    return (Path(base_settings.adapter_dir) / "adapter_config.json").exists()


def app():
    backend = st.session_state.get("router_backend", "llm") if adapter_available() else "llm"
    return _app(backend)


def init_session():
    ss = st.session_state
    ss.setdefault("chat_thread", f"chat-{uuid.uuid4().hex[:8]}")
    ss.setdefault("chat_turns", [])
    ss.setdefault("plan_thread", None)
    ss.setdefault("plan_form", {})
    ss.setdefault("plan_done", None)
    ss.setdefault("trip_places", [])
    ss.setdefault("runs", [])


def pending(thread: str | None):
    if not thread:
        return None
    graph, _ = app()
    return pending_interrupt(graph, thread)


def thread_state(thread: str) -> dict:
    graph, _ = app()
    return graph.get_state({"configurable": {"thread_id": thread}}).values


def run(thread: str, text: str | None = None, resume=None, page: str = "", label: str = "Working on it…") -> TurnResult | None:
    """Run one turn (or resume a paused one) with a live 'Nile route' of the steps; log it for Agent insights."""
    graph, _ = app()
    events: list[dict] = []
    with st.status(label if resume is None else "Picking up where we paused…", expanded=True) as status:
        live = st.empty()

        def on_event(e):
            events.append(e)
            live.markdown(trace_html(events), unsafe_allow_html=True)

        try:
            r = run_turn(graph, thread, text=text, resume=resume, on_event=on_event)
        except Exception as exc:  # rate limits, auth errors: show them instead of crashing the page
            status.update(label="The request failed", state="error", expanded=True)
            st.error(f"The model provider returned an error, so nothing was changed. {type(exc).__name__}: {exc}")
            return None
        status.update(label="Waiting for you" if r.status == "paused" else "Done", state="complete", expanded=False)
    _log(thread, text, r, page)
    return r


def _log(thread, text, r: TurnResult, page):
    runs = st.session_state.runs
    rec = runs[-1] if (text is None and runs and runs[-1]["thread"] == thread) else None
    if rec is None:
        rec = {"id": uuid.uuid4().hex[:6], "thread": thread, "page": page, "question": text or "", "latency": 0.0,
               "started": time.strftime("%H:%M")}
        runs.append(rec)
    st_ = r.state
    rec.update(latency=rec["latency"] + r.latency_s, status=r.status, intent=st_.get("intent"),
               backend=st_.get("router_backend"), reason=st_.get("route_reason", ""), trace=list(st_.get("trace", [])),
               documents=[(d.metadata.get("source"), d.page_content.split("\n")[0][:90])
                          for d in st_.get("documents") or [] if hasattr(d, "metadata")],
               review=st_.get("review_status") or ("pending" if r.status == "paused" and r.interrupt
                                                    and r.interrupt.get("type") == "itinerary_review" else ""))
    del runs[:-40]


def show_trace(events):
    H(trace_html(events))
