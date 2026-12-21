"""Headless UI tests with Streamlit's AppTest + the mock LLM.

Covers the six-page app: page loading, the plan form -> review pause -> approve -> saved trip,
the assistant chat with routing chips, My itineraries and Agent insights.
"""
from pathlib import Path

import pytest

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")


@pytest.fixture()
def at(tmp_path, monkeypatch):
    for k, v in {"LLM_PROVIDER": "mock", "EMBEDDINGS_PROVIDER": "hash", "ROUTER_BACKEND": "llm",
                 "VECTOR_STORE": "memory", "CHROMA_DIR": str(tmp_path / "chroma"),
                 "CHECKPOINT_DB": str(tmp_path / "cp.sqlite"), "SAVED_TRIPS_DB": str(tmp_path / "trips.sqlite"),
                 "LORA_ADAPTER_DIR": str(tmp_path / "no_adapter")}.items():
        monkeypatch.setenv(k, v)
    import importlib

    import streamlit as st

    import egypt_travel.config as cfg
    importlib.reload(cfg)                       # pick up the env vars
    st.cache_resource.clear()
    from streamlit.testing.v1 import AppTest
    t = AppTest.from_file(APP, default_timeout=90)
    t.run()
    return t


def md(at):
    return "\n".join(m.value for m in at.markdown)


def button(at, label):
    return next(b for b in at.button if b.label.startswith(label))


@pytest.mark.parametrize("page,text", [("views/overview.py", "Your journey starts here"),
                                       ("views/explore.py", "sights match"),
                                       ("views/plan.py", "What happens next"),
                                       ("views/assistant.py", "Ask anything about travel in Egypt"),
                                       ("views/itineraries.py", "No saved trips yet"),
                                       ("views/insights.py", "No runs yet")])
def test_pages_load(at, page, text):
    at.switch_page(page).run()
    assert not at.exception
    assert text in md(at)


def test_plan_review_approve_and_save(at):
    at.switch_page("views/plan.py").run()
    button(at, "Generate itinerary").click().run()
    assert not at.exception
    page = md(at)
    assert "Estimated cost per person" in page and "Day 1" in page
    assert "Fixed before you saw it" in page          # the validator repair loop ran
    button(at, "Approve plan").click().run()
    assert not at.exception
    assert "Approved and saved" in md(at)

    at.switch_page("views/itineraries.py").run()
    assert "Egypt highlights" in md(at) and "No saved trips yet" not in md(at)

    at.switch_page("views/insights.py").run()
    assert not at.exception
    assert "Steps of this run" in md(at) and "Itinerary checker" in md(at)


def test_assistant_answers_with_route_chips(at):
    at.switch_page("views/assistant.py").run()
    at.chat_input[0].set_value("What should I know before visiting Abu Simbel?").run()
    assert not at.exception
    assert "Answered from travel guides" in md(at)
