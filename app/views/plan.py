import datetime as dt
import uuid

import streamlit as st
from ui.agent import app, pending, run, thread_state
from ui.components import ROUTE_LABELS, H, checks_html, chip, cost_html, day_rail_html, esc, header, steps
from ui.store import save_trip

P = st.session_state["PAGES"]
ss = st.session_state
graph, deps = app()
places, s = deps.catalog.places, deps.settings
intr = pending(ss.plan_thread)


def next_steps_html():
    rows = ""
    for i, (t, d, node) in enumerate([
            ("Read your preferences", "Asks you first if days or budget are missing", "extract_requirements"),
            ("Search the travel guides", "16 guides and 55 sites, sources are checked", "retrieve, grade_documents"),
            ("Draft a day-by-day plan", "Only sights from the catalog", "plan_itinerary"),
            ("Check time, distance and budget", f"Fixes problems itself, up to {s.max_plan_revisions} times", "validate_itinerary"),
            ("You review and approve", "Approve, ask for changes or discard", "human_review")], 1):
        bg = "#C49A48" if i in (1, 5) else "#DCE8E5"
        rows += (f'<div style="display:flex;gap:12px;margin-top:12px"><div style="width:26px;height:26px;border-radius:50%;'
                 f'background:{bg};color:#173B43;display:grid;place-items:center;font-weight:700;font-size:12.5px;flex:none">{i}</div>'
                 f'<div><div style="font-weight:600;font-size:14px">{t}</div><div class="nb-muted">{d}</div>'
                 f'<div style="font-size:12px;color:#7C8B8E">{node}</div></div></div>')
    return f'<div class="nb-h">What happens next</div>{rows}'


# ------------------------------------------------------------------ finished: saved trip
if ss.plan_done:
    done = ss.plan_done
    header("Plan my trip", "Your trip is approved and saved")
    steps(5)
    with st.container(key="card_done"):
        H(f'<div style="display:flex;justify-content:space-between;align-items:center"><div class="nb-h" style="font-size:18px">'
          f'{esc(done["title"])}</div>{chip("Approved and saved", "ok")}</div>')
        st.markdown(done["answer"])
    c1, c2, _ = st.columns([1, 1, 3])
    if c1.button("Plan another trip", type="primary", width="stretch"):
        ss.plan_done, ss.plan_form, ss.trip_places = None, {}, []
        st.rerun()
    if c2.button("Open My itineraries", key="teal_open_its", width="stretch"):
        st.switch_page(P["itineraries"])

# ------------------------------------------------------------------ HITL pause 1: clarification
elif intr and intr["type"] == "clarification":
    header("Plan my trip", "The planner needs a few details before it searches", waiting="Waiting for your answer")
    steps(1, waiting=True)
    with st.container(key="card_clarify"):
        missing = ", ".join({"days": "trip length", "budget_usd": "budget", "interests": "interests"}.get(m, m)
                            for m in intr.get("missing", []))
        H(f'<div class="nb-h" style="font-size:18px">A few details first</div><div style="font-size:15px;margin:6px 0 4px">'
          f'{esc(intr["question"])}</div><div class="nb-muted">Missing: {esc(missing)}. The conversation is saved, so you can '
          'come back later.</div>')
        with st.form("clarify_form", border=False):
            reply = st.text_input("Your answer", placeholder="For example: 7 days, about 1,200 USD, history and diving")
            if st.form_submit_button("Send answer", type="primary") and reply.strip():
                run(ss.plan_thread, resume=reply.strip(), page="plan")
                st.rerun()

# ------------------------------------------------------------------ HITL pause 2: review
elif intr and intr["type"] == "itinerary_review":
    state = thread_state(ss.plan_thread)
    itin, req = state.get("itinerary") or {}, state.get("requirements") or {}
    cost, issues, trace = itin.get("cost") or {}, state.get("issues") or [], state.get("trace") or []
    vals = [e for e in trace if e["node"] == "validate_itinerary"]
    fixed = (vals[0].get("issues") or []) if len(vals) > 1 and vals[0].get("errors") else []
    meta = ss.get("plan_meta", {})
    header("Plan my trip", "Review the draft before it is saved", waiting="Waiting for your review")
    steps(4, waiting=True)
    left, right = st.columns([1.6, 1], gap="large")
    with left:
        with st.container(key="card_itin"):
            sources = {d.metadata.get("source") for d in state.get("documents") or [] if hasattr(d, "metadata")}
            sub = ", ".join(x for x in [f'{req.get("days")} days', meta.get("dates", ""), meta.get("who", ""),
                                        (itin.get("style") or req.get("travel_style") or "mid") + " style"] if x)
            H(f'<div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:6px">'
              f'<div><div class="nb-h" style="font-size:18px">{esc(itin.get("title", "Your trip"))}</div>'
              f'<div class="nb-muted">{esc(sub)}</div></div>{chip(f"{len(sources)} guide sources", "mist")}</div>')
            H(day_rail_html(itin.get("days", []), places, s.max_day_hours))
        with st.expander("Read the full plan"):
            st.markdown(intr.get("draft", ""))
    with right:
        with st.container(key="card_cost"):
            H(cost_html(cost, req.get("budget_usd")))
        with st.container(key="card_checks"):
            H('<div class="nb-h">Checks</div>' + checks_html(issues, cost, req.get("budget_usd"), fixed))
        with st.container(key="card_actions"):
            fb = st.text_input("What should change?", placeholder="For example: add a sunrise balloon ride in Luxor",
                               label_visibility="collapsed")
            b1, b2, b3 = st.columns([1.1, 1.3, 0.9])
            if b1.button("Approve plan", type="primary", width="stretch"):
                r = run(ss.plan_thread, resume={"action": "approve"}, page="plan")
                if r and r.status == "done":
                    fin = r.state.get("itinerary") or itin
                    save_trip(fin, r.answer, r.state.get("requirements") or req, meta.get("dates", ""))
                    ss.plan_done = {"title": fin.get("title", "Your trip"), "answer": r.answer}
                    ss.plan_thread = None
                st.rerun()
            if b2.button("Request changes", key="teal_revise", width="stretch", disabled=not fb.strip()):
                run(ss.plan_thread, resume={"action": "revise", "feedback": fb.strip()}, page="plan")
                st.rerun()
            if b3.button("Discard", key="danger_discard", width="stretch"):
                run(ss.plan_thread, resume={"action": "reject"}, page="plan")
                ss.plan_thread = None
                st.toast("Plan discarded")
                st.rerun()

# ------------------------------------------------------------------ step 1: the form
else:
    header("Plan my trip", "Tell us what kind of trip you want")
    steps(1)
    pf = ss.plan_form
    if ss.get("plan_last_answer"):
        with st.container(key="mist_last"):
            H(f'<div class="nb-h">{esc(ss.plan_last_answer[0])}</div>')
            st.markdown(ss.plan_last_answer[1])
    left, right = st.columns([1.75, 1], gap="large")
    city_opts = sorted({p["city"] for p in places.values()})
    default_cities = [c for c in pf.get("cities", []) if c in city_opts]
    if pf.get("cities_text"):
        default_cities += [c for c in city_opts if c.lower() in pf["cities_text"].lower() and c not in default_cities]
    with left:
        with st.container(key="card_form"):
            with st.container():
                cities = st.multiselect("Destinations", city_opts, default=default_cities or ["Cairo"],
                                        help="The plan uses only these cities. Add Giza for the pyramids.")
                c1, c2 = st.columns([2, 1])
                start = dt.date.today() + dt.timedelta(days=30)
                dates = c1.date_input("Travel dates", value=(start, start + dt.timedelta(days=6)), format="DD/MM/YYYY",
                                      min_value=dt.date.today(), key="plan_dates")
                rng = list(dates) if isinstance(dates, (tuple, list)) else [dates]
                days = (rng[1] - rng[0]).days + 1 if len(rng) == 2 else None
                too_long = bool(days and days > 21)
                with c2:
                    H('<div style="font-size:14px;margin-bottom:6px">Trip length</div>'
                      f'<div style="height:40px;display:flex;align-items:center;padding:0 12px;border-radius:10px;'
                      f'background:#DCE8E5;color:#173B43;font-weight:700">'
                      f'{(str(days) + (" day" if days == 1 else " days")) if days else "Pick an end date"}</div>')
                if too_long:
                    st.warning("Trips can be up to 21 days. Pick an earlier end date.")
                c3, c4 = st.columns(2)
                budget = c3.slider("Budget per person (USD)", 100, 5000, 1200, step=50)
                if days:
                    rates = deps.catalog.daily_cost_usd
                    fits = [n for n, k in (("Luxury", "luxury"), ("Mid-range", "mid"), ("Budget", "budget"))
                            if rates[k] * days <= budget]
                    if not fits:
                        c3.error(f"{days} days need at least about {rates['budget'] * days} USD even in budget style "
                                 f"(basic hotel, food, local transport). Raise the budget or pick fewer days.")
                    else:
                        c3.caption(f"Fits: {', '.join(fits)} style. The plan will stay within {budget:,} USD.")
                travelers = c4.number_input("Travellers", 1, 12, value=2)
                c5, c6 = st.columns(2)
                style = c5.segmented_control("Travel style", ["Budget", "Mid-range", "Luxury"], default="Mid-range")
                pace = c6.segmented_control("Pace", ["Relaxed", "Balanced", "Packed"], default="Balanced")
                interests = st.pills("Interests", ["History", "Museums", "Diving", "Beaches", "Culture", "Food",
                                                   "Adventure", "Nature", "Desert"], selection_mode="multi",
                                     default=["History", "Museums"])
                must = pf.get("must_see", [])
                if must:
                    H('<div class="lbl" style="font-size:13px;font-weight:600;margin-bottom:4px">Must-see sights from Explore</div>'
                      + "".join(chip(m, "mist") for m in must))
                notes = st.text_area("Anything else?", placeholder="For example: I land in Cairo at noon on the first day.",
                                     height=80)
                go = st.button("Generate itinerary", type="primary", disabled=not days or too_long)
    with right:
        with st.container(key="card_next"):
            H(next_steps_html())
        with st.container(key="mist_tip"):
            H('<div class="nb-muted" style="color:#173B43">Planning usually takes 15 to 40 seconds. The gold steps wait '
              'for you, and the page keeps your place if you leave.</div>')
    if go:
        if not cities:
            st.warning("Choose at least one destination.")
        else:
            dates_txt = f"{rng[0]:%d %b %Y} to {rng[1]:%d %b %Y}"
            text = (f"Plan a trip to Egypt of {days} days for {travelers} traveller{'s' if travelers > 1 else ''}, visiting "
                    f"ONLY these cities: {', '.join(cities)} (no other cities). Budget about {budget} USD per person, {(style or 'Mid-range').lower()} style, "
                    f"{(pace or 'Balanced').lower()} pace. Interests: {', '.join(interests or []) or 'history'}."
                    + (f" Must-see: {', '.join(must)}." if must else "") + (f" {notes.strip()}" if notes.strip() else "")
                    + (f" Arriving in {cities[0]}." if cities else ""))
            ss.plan_thread = f"plan-{uuid.uuid4().hex[:8]}"
            ss.plan_meta = {"dates": dates_txt, "who": f"{travelers} traveller{'s' if travelers > 1 else ''}"}
            ss.plan_last_answer = None
            r = run(ss.plan_thread, text=text, page="plan", label="Drafting your trip…")
            if r and r.status == "done":       # the router did not treat it as a trip request
                ss.plan_last_answer = (ROUTE_LABELS.get(r.state.get("intent"), "Answer"), r.answer)
                ss.plan_thread = None
            st.rerun()
