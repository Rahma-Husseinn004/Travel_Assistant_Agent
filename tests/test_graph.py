"""End-to-end graph tests with the scripted mock LLM: every branch, loop and HITL interrupt."""
from egypt_travel.runner import pending_interrupt, run_turn


def nodes(r):
    return [e["node"] for e in r.trace]


def test_general_and_out_of_scope(app):
    g, _ = app
    r = run_turn(g, "t1", "Hello!")
    assert r.status == "done" and r.state["intent"] == "general_chat" and "retrieve" not in nodes(r)
    r = run_turn(g, "t2", "Plan a trip to Paris for me")
    assert r.state["intent"] == "out_of_scope"


def test_guide_qa_with_answer_regeneration(app):
    g, _ = app
    r = run_turn(g, "t3", "How many days should I spend in Luxor and what to see on each bank?")
    assert r.status == "done" and r.state["intent"] == "guide_qa"
    assert nodes(r).count("generate_answer") == 2          # first answer rejected by the grounding check


def test_retrieval_rewrite_loop_is_bounded(app):
    g, deps = app
    deps.settings.min_relevant_docs = 50                    # impossible threshold -> loop until the cap
    r = run_turn(g, "t4", "that temple near the Sudan border where the sun comes in twice a year")
    assert nodes(r).count("rewrite_query") == deps.settings.max_retrieval_retries
    assert r.state["retrieval_attempts"] == deps.settings.max_retrieval_retries + 1
    assert r.status == "done"


def test_facts_lookup_follow_up(app):
    g, _ = app
    run_turn(g, "t5", "How many days should I spend in Luxor?")
    r = run_turn(g, "t5", "How much is the ticket for Karnak?")
    assert r.state["intent"] == "facts_lookup" and "facts_lookup" in nodes(r)
    assert any(d.metadata.get("place_id") == "karnak" for d in r.state["documents"])


def test_trip_plan_two_interrupts_and_repair_loop(app):
    g, _ = app
    r = run_turn(g, "t6", "Plan an Egypt trip for me, I love history and diving")
    assert r.status == "paused" and r.interrupt["type"] == "clarification"
    assert pending_interrupt(g, "t6")["type"] == "clarification"

    r = run_turn(g, "t6", resume="7 days, 1200 USD, mid-range")
    assert r.status == "paused" and r.interrupt["type"] == "itinerary_review"
    validations = [e for e in r.trace if e["node"] == "validate_itinerary"]
    assert validations[0]["errors"] > 0 and validations[-1]["errors"] < validations[0]["errors"]

    r = run_turn(g, "t6", resume={"action": "revise", "feedback": "Add a hot-air balloon"})
    assert r.status == "paused" and r.state["review_status"] == "revision_requested"

    r = run_turn(g, "t6", resume={"action": "approve"})
    assert r.status == "done" and r.state["review_status"] == "approved"


def test_reject_with_text_resume(app):
    g, _ = app
    r = run_turn(g, "t7", "Plan 3 days in Aswan and Luxor for 400 USD, I love history")
    assert r.status == "paused" and r.interrupt["type"] == "itinerary_review"   # complete request: no clarification
    r = run_turn(g, "t7", resume="discard")
    assert r.status == "done" and r.state["review_status"] == "rejected"
