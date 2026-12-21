import streamlit as st
from ui.agent import pending, thread_state
from ui.components import H, chip, esc, header
from ui.illustrations import ill
from ui.store import list_trips

P = st.session_state["PAGES"]
waiting = pending(st.session_state.plan_thread)
header("Overview", "Plan, explore and review your Egypt trips",
       waiting="A trip is waiting for your review" if waiting and waiting["type"] == "itinerary_review" else None)

H(f'<div class="nb-hero"><div class="bg">{ill("giza", 250, 14)}</div><div class="shade"></div><div class="txt">'
  '<div class="eyebrow">Welcome to Egypt</div><div class="big">Your journey starts here.</div>'
  '<div class="p">Tell us your days, budget and interests. The planner drafts a trip, checks it for long days and '
  'far-apart sights, and waits for your approval.</div></div></div>')

c1, c2 = st.columns([5, 1.2], vertical_alignment="bottom")
where = c1.text_input("Where will you explore?", placeholder="Where will you explore? Try Luxor, Aswan or the Red Sea",
                      label_visibility="collapsed")
if c2.button("Plan my trip", type="primary", width="stretch"):
    if where.strip():
        st.session_state.plan_form = {**st.session_state.plan_form, "cities_text": where.strip()}
    st.switch_page(P["plan"])

left, right = st.columns([2.3, 1], gap="large")
with left:
    H('<div class="nb-h" style="margin-top:6px">Popular destinations</div>')
    cols = st.columns(4)
    for col, (kind, name, city, days, tags) in zip(cols, [
            ("giza", "Giza and Cairo", "Cairo", "3 to 4 days", ["Pyramids", "Museums"]),
            ("luxor", "Luxor", "Luxor", "2 to 3 days", ["Temples", "Tombs"]),
            ("aswan", "Aswan", "Aswan", "2 days", ["Nile", "Nubian culture"]),
            ("redsea", "Red Sea coast", "Hurghada", "3 to 5 days", ["Snorkelling", "Beaches"])]):
        with col.container(key=f"card_dest_{kind}"):
            H(f'{ill(kind, 150, 10)}<div class="nb-place-name">{name}</div><div class="nb-muted">Suggested stay: {days}</div>'
              f'<div style="margin-top:6px">{"".join(chip(t) for t in tags)}</div>')
            if st.button("Explore", key=f"exp_{kind}", width="stretch"):
                st.session_state.explore_city = city
                st.switch_page(P["explore"])

with right:
    trips = list_trips()
    with st.container(key="card_saved"):
        H(f'<div style="display:flex;justify-content:space-between"><div class="nb-h">Saved itineraries</div>'
          f'<div class="nb-muted">{len(trips)} saved</div></div>')
        if waiting and waiting["type"] == "itinerary_review":
            itin = thread_state(st.session_state.plan_thread).get("itinerary") or {}
            H(f'<div style="display:flex;gap:10px;align-items:center;margin:8px 0"><div style="width:66px">{ill("luxor", 48, 8)}</div>'
              f'<div style="flex:1"><b style="font-size:14px">{esc(itin.get("title", "Your trip"))}</b><div class="nb-muted">'
              f'{len(itin.get("days", []))} days</div></div>{chip("In review", "warn")}</div>')
        for t in trips[:3]:
            H(f'<div style="display:flex;gap:10px;align-items:center;margin:8px 0"><div style="width:66px">{ill("aswan", 48, 8)}</div>'
              f'<div style="flex:1"><b style="font-size:14px">{esc(t["name"])}</b><div class="nb-muted">{t["days"]} days, '
              f'{esc(t["cities"])}</div></div>{chip("Approved", "ok")}</div>')
        if not trips and not waiting:
            H('<div class="nb-muted" style="margin:8px 0">No trips yet. Approved plans appear here.</div>')
        if st.button("Open My itineraries", width="stretch"):
            st.switch_page(P["itineraries"])
    with st.container(key="mist_ask"):
        H('<div class="nb-h">Ask the travel assistant</div>')
        for q in ["What should I know before visiting Abu Simbel?", "Is December too busy for Luxor?"]:
            if st.button(q, key=f"ask_{q[:12]}", width="stretch"):
                st.session_state.chat_prefill = q
                st.switch_page(P["assistant"])
