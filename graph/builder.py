"""Graph assembly + a one-call factory that wires settings, models, data and checkpointer."""
from __future__ import annotations

import sqlite3

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from ..catalog import Catalog
from ..config import Settings
from ..config import settings as default_settings
from ..ingestion.index import build_vectorstore, load_vectorstore
from ..llm import make_embeddings, make_llms
from .edges import make_edges
from .nodes import Deps, make_nodes
from .state import AgentState


def build_graph(deps: Deps, checkpointer=None):
    n, e = make_nodes(deps), make_edges(deps.settings)
    g = StateGraph(AgentState)
    for name, fn in n.items():
        g.add_node(name, fn)

    g.add_edge(START, "router")
    g.add_conditional_edges("router", e["route_by_intent"],
                            ["retrieve", "facts_lookup", "extract_requirements", "general_chat", "out_of_scope"])
    g.add_edge("general_chat", "finalize")
    g.add_edge("out_of_scope", "finalize")
    # Q&A: retrieval loop + answer-grounding loop
    g.add_conditional_edges("facts_lookup", e["after_facts_lookup"], ["generate_answer", "retrieve"])
    g.add_edge("retrieve", "grade_documents")
    g.add_conditional_edges("grade_documents", e["after_grading"], ["rewrite_query", "generate_answer", "plan_itinerary"])
    g.add_edge("rewrite_query", "retrieve")
    g.add_edge("generate_answer", "grade_answer")
    g.add_conditional_edges("grade_answer", e["after_answer_grade"], ["finalize", "rewrite_query", "generate_answer"])
    # Trip planning: HITL clarification, repair loop, HITL review
    g.add_conditional_edges("extract_requirements", e["after_requirements"], ["prepare_clarification", "retrieve"])
    g.add_edge("prepare_clarification", "ask_clarification")
    g.add_edge("ask_clarification", "extract_requirements")
    g.add_edge("plan_itinerary", "validate_itinerary")
    g.add_conditional_edges("validate_itinerary", e["after_validation"], ["plan_itinerary", "render_itinerary"])
    g.add_edge("render_itinerary", "human_review")
    g.add_conditional_edges("human_review", e["after_review"], ["plan_itinerary", "finalize"])
    g.add_edge("finalize", END)
    return g.compile(checkpointer=checkpointer if checkpointer is not None else InMemorySaver())


def sqlite_checkpointer(path):
    """Durable checkpoints (paused HITL threads survive app restarts). Falls back to memory."""
    try:
        from langgraph.checkpoint.sqlite import SqliteSaver
        return SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))
    except ImportError:
        return InMemorySaver()


def make_deps(s: Settings | None = None, persist_index: bool = True, load_lora: bool | None = None) -> Deps:
    s = s or default_settings
    catalog = Catalog.load(s.data_dir)
    llm, creative = make_llms(s)
    emb = make_embeddings(s)
    vs = load_vectorstore(s, emb, catalog) if persist_index else build_vectorstore(s, emb, catalog, persist=False)
    lora = None
    if load_lora if load_lora is not None else s.router_backend == "hybrid":
        from ..peft_router.router import try_load_router
        lora = try_load_router(s)
    return Deps(settings=s, llm=llm, creative_llm=creative, vectorstore=vs, catalog=catalog, lora_router=lora)


def make_app(s: Settings | None = None, durable: bool = True, persist_index: bool = True):
    """Return (compiled_graph, deps) ready to use."""
    s = s or default_settings
    deps = make_deps(s, persist_index=persist_index)
    cp = sqlite_checkpointer(s.checkpoint_db) if durable else InMemorySaver()
    return build_graph(deps, cp), deps
