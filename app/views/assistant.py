import uuid

import streamlit as st
from ui.agent import app, pending, run, thread_state
from ui.components import EYE, H, chip, esc, header, run_meta, trace_html
from ui.store import list_trips, save_trip

P = st.session_state["PAGES"]
ss = st.session_state
graph, deps = app()
intr = pending(ss.chat_thread)
header("Travel assistant", "Answers from the travel guides, connected to your current trip",
       waiting="Waiting for your reply" if intr else None)


def send(text=None, resume=None, shown=None):
    ss.chat_turns.append({"role": "user", "content": shown or text})
    r = run(ss.chat_thread, text=text, resume=resume, page="assistant", label="Thinking…")
    if r is None:
        ss.chat_turns.append({"role": "assistant", "content": "That request failed. Please try again in a moment."})
        return
    events = [e for e in r.trace if e["node"] != "user"]
    turn = {"role": "assistant", "meta": run_meta(r.state, events, r.latency_s), "trace": events}
    if r.status == "paused":
        i = r.interrupt
        turn["content"] = (f"**A few details first:** {i['question']}" if i["type"] == "clarification"
                           else "I drafted an itinerary. Review it below, then approve it, ask for changes in the chat, or discard it.")
    else:
        turn["content"] = r.answer
        if r.state.get("review_status") == "approved":
            save_trip(r.state.get("itinerary") or {}, r.answer, r.state.get("requirements") or {})
            turn["content"] += "\n\n_Saved to My itineraries._"
    ss.chat_turns.append(turn)


left, right = st.columns([1.75, 1], gap="large")
with left:
    box = st.container(height=560, key="card_chat")
    with box:
        if not ss.chat_turns:
            H(f'<div class="nb-empty">{EYE}<div class="h">Ask anything about travel in Egypt</div>'
              'Seasons, transport, tickets, safety, or "plan me a trip". Every answer shows its sources.</div>')
        for t in ss.chat_turns:
            with st.chat_message(t["role"], avatar="🧳" if t["role"] == "user" else "🧭"):
                st.markdown(t["content"])
                if t.get("meta"):
                    H(t["meta"])
                    with st.expander("How the agent got here"):
                        H(trace_html(t["trace"]))
        if intr and intr["type"] == "itinerary_review":
            with st.chat_message("assistant", avatar="🧭"):
                st.markdown(intr.get("draft", ""))
                b1, b2, _ = st.columns([1, 1, 2])
                if b1.button("Approve plan", type="primary", width="stretch"):
                    send(resume={"action": "approve"}, shown="Approved the plan.")
                    st.rerun()
                if b2.button("Discard", key="danger_chat_discard", width="stretch"):
                    send(resume={"action": "reject"}, shown="Discarded the plan.")
                    st.rerun()
    sugg = st.pills("Suggestions", ["Is my itinerary realistic?", "Best historical places in Luxor",
                                    "What should I know before visiting Abu Simbel?", "How do I get from Luxor to Hurghada?"],
                    label_visibility="collapsed", key=f"sugg_{len(ss.chat_turns)}")
    placeholder = ("Type the missing details…" if intr and intr["type"] == "clarification"
                   else "Type the changes you want…" if intr else "Ask about travel in Egypt")
    text = st.chat_input(placeholder)
    prefill = ss.pop("chat_prefill", None)
    q = text or sugg or prefill
    if q:
        if intr and intr["type"] == "clarification":
            send(resume=q, shown=q)
        elif intr:
            send(resume={"action": "revise", "feedback": q}, shown=f"Please change: {q}")
        else:
            send(text=q)
        st.rerun()
    if ss.chat_turns and st.button("New conversation", icon=":material/refresh:"):
        ss.chat_turns, ss.chat_thread = [], f"chat-{uuid.uuid4().hex[:8]}"
        st.rerun()

with right:
    plan_intr = pending(ss.plan_thread)
    trips = list_trips()
    with st.container(key="card_context"):
        if plan_intr and plan_intr["type"] == "itinerary_review":
            itin = thread_state(ss.plan_thread).get("itinerary") or {}
            status, title = chip("In review", "warn"), itin.get("title", "Your trip")
            days = [(d["day"], ", ".join(deps.catalog.places[p]["name"] for p in d.get("place_ids") or []
                                         if p in deps.catalog.places) or (d.get("transfer") or "Free day").replace("->", "to"))
                    for d in itin.get("days", [])]
        elif trips:
            import json
            t = trips[0]
            itin = json.loads(t["itinerary"])
            status, title = chip("Approved", "ok"), t["name"]
            days = [(d["day"], ", ".join(deps.catalog.places[p]["name"] for p in d.get("place_ids") or []
                                         if p in deps.catalog.places) or "Free day") for d in itin.get("days", [])]
        else:
            status, title, days = "", "", []
        if title:
            rows = "".join(f'<div style="display:flex;gap:10px;padding:6px 8px;font-size:13px"><b style="width:48px;color:#173B43;'
                           f'flex:none">Day {d}</b><span>{esc(txt)}</span></div>' for d, txt in days)
            H(f'<div style="display:flex;justify-content:space-between;align-items:center"><div class="nb-h">Your current trip</div>'
              f'{status}</div><div style="font-weight:600;margin:4px 0 6px">{esc(title)}</div>{rows}'
              '<div class="nb-muted" style="margin-top:8px">Ask about this trip, or open it in Plan my trip to change it.</div>')
        else:
            H('<div class="nb-h">Your current trip</div><div class="nb-muted">No trip yet. Plan one and it appears here.</div>')
            if st.button("Plan my trip", type="primary", width="stretch"):
                st.switch_page(P["plan"])
