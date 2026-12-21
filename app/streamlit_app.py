"""Rehla: the Streamlit interface of the Egypt Travel Intelligence agent (six pages, one shared agent).

    streamlit run app/streamlit_app.py

The app builds its own agent from src/egypt_travel and data/ at start-up (cached), so it does not need
the notebook to be running.
"""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(APP_DIR.parent / "src"))
sys.path.insert(0, str(APP_DIR))

from ui.agent import adapter_available, app, init_session, pending  # noqa: E402
from ui.components import EYE, H  # noqa: E402
from ui.store import list_trips  # noqa: E402
from ui.theme import CSS  # noqa: E402

st.set_page_config(page_title="Rehla | Egypt Travel Intelligence", page_icon="🧭", layout="wide",
                   initial_sidebar_state="expanded")
H(CSS)
init_session()

PAGES = {
    "overview": st.Page("views/overview.py", title="Overview", icon=":material/home:", default=True),
    "explore": st.Page("views/explore.py", title="Explore Egypt", icon=":material/explore:", url_path="explore"),
    "plan": st.Page("views/plan.py", title="Plan my trip", icon=":material/map:", url_path="plan"),
    "assistant": st.Page("views/assistant.py", title="Travel assistant", icon=":material/forum:", url_path="assistant"),
    "itineraries": st.Page("views/itineraries.py", title="My itineraries", icon=":material/bookmark:", url_path="itineraries"),
    "insights": st.Page("views/insights.py", title="Agent insights", icon=":material/monitoring:", url_path="insights"),
}
st.session_state["PAGES"] = PAGES
nav = st.navigation(list(PAGES.values()), position="hidden")

graph, deps = app()
waiting = pending(st.session_state.plan_thread) or pending(st.session_state.chat_thread)
n_trips = len(list_trips())

with st.sidebar:
    H(f'<div class="nb-brand">{EYE}<div><div class="nb-brand-name">Rehla</div>'
      f'<div class="nb-brand-sub">Egypt Travel Intelligence</div></div></div>')
    H('<div class="nb-online"><i style="background:#C49A48"></i>Waiting for you</div>' if waiting
      else '<div class="nb-online"><i style="background:#6FC49A"></i>Agent online</div>')
    H('<div class="nb-menu-h">Menu</div>')
    for key, page in PAGES.items():
        label = page.title + (f"  ({n_trips})" if key == "itineraries" and n_trips else "")
        st.page_link(page, label=label, icon=page.icon, width="stretch")
    s = deps.settings
    model = {"groq": s.groq_model, "openai": s.openai_model}.get(s.llm_provider, "offline demo")
    with st.expander("Settings", icon=":material/tune:"):
        if adapter_available():
            st.radio("Intent router", ["llm", "hybrid"], key="router_backend", horizontal=False,
                     format_func=lambda b: "Language model" if b == "llm" else "LoRA + model fallback")
        else:
            st.caption("LoRA router: not trained yet (python scripts/train_lora_router.py).")
        s.max_retrieval_retries = st.slider("Search rewrites allowed", 0, 4, s.max_retrieval_retries)
        s.min_relevant_docs = st.slider("Relevant sources required", 1, 6, s.min_relevant_docs)
        s.max_plan_revisions = st.slider("Automatic plan repairs", 0, 4, s.max_plan_revisions)
        s.max_day_hours = float(st.slider("Hours of sightseeing per day", 6, 14, int(s.max_day_hours)))
    H(f'<div class="nb-foot">Model <b>{model}</b> on {s.llm_provider}<br>Router <b>'
      f'{"LoRA + model" if deps.lora_router else "language model"}</b><br>'
      f'{len(deps.catalog.places)} sites, 16 guides indexed</div>')

nav.run()
