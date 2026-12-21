import pandas as pd
import streamlit as st
from ui.agent import app
from ui.components import H, header, place_card_html

P = st.session_state["PAGES"]
_, deps = app()
places = deps.catalog.places
header("Explore Egypt", f"{len(places)} sites from the travel guides and the site catalog")

cities = sorted({p["city"] for p in places.values()})
tags = sorted({t for p in places.values() for t in p["tags"]})
default_city = st.session_state.pop("explore_city", None)
with st.container(key="card_filters"):
    f1, f2, f3 = st.columns([2.2, 1.2, 1.4])
    query = f1.text_input("Search", placeholder="Search sights, cities or interests", label_visibility="collapsed")
    city = f2.selectbox("City", ["All cities"] + cities, label_visibility="collapsed",
                        index=(cities.index(default_city) + 1) if default_city in cities else 0)
    max_price = f3.select_slider("Max ticket", options=[0, 300, 500, 800, 1200, 2000, 8000], value=8000,
                                 format_func=lambda v: "Free only" if v == 0 else ("Any price" if v == 8000 else f"Up to {v:,} EGP"),
                                 label_visibility="collapsed")
    picked = st.pills("Interests", tags, selection_mode="multi", label_visibility="collapsed")

rows = [p for p in places.values()
        if (city == "All cities" or p["city"] == city) and p["price_egp"] <= max_price
        and (not picked or set(picked) & set(p["tags"]))
        and (not query or query.lower() in (p["name"] + " " + p["city"] + " " + " ".join(p["tags"])).lower())]
trip = st.session_state.trip_places

left, right = st.columns([1.9, 1], gap="large")
with left:
    H(f'<div class="nb-muted" style="margin:2px 0 6px">{len(rows)} sights match</div>')
    show = rows[: st.session_state.get("explore_n", 9)]
    for i in range(0, len(show), 3):
        cols = st.columns(3)
        for col, p in zip(cols, show[i:i + 3]):
            with col.container(key=f"card_{p['id']}"):
                H(place_card_html(p))
                added = p["id"] in trip
                if st.button("Added to trip" if added else "Add to trip", key=f"add_{p['id']}", width="stretch",
                             type="secondary" if added else "primary", icon=":material/check:" if added else ":material/add:"):
                    (trip.remove if added else trip.append)(p["id"])
                    st.rerun()
    if len(rows) > len(show) and st.button("Show more sights"):
        st.session_state.explore_n = st.session_state.get("explore_n", 9) + 9
        st.rerun()
    if not rows:
        H('<div class="nb-empty"><div class="h">No sights match</div>Clear a filter or try another city.</div>')

with right:
    with st.container(key="card_map"):
        mp = pd.DataFrame([{"lat": p["lat"], "lon": p["lon"], "name": p["name"],
                            "color": "#C49A48" if p["id"] in trip else "#173B43",
                            "size": 900 if p["id"] in trip else 500} for p in (rows or places.values())])
        st.map(mp, latitude="lat", longitude="lon", color="color", size="size", height=430)
        chosen = [places[i] for i in trip if i in places]
        H(f'<div class="nb-h" style="margin-top:6px">{len(chosen)} sights in your trip</div><div class="nb-muted">'
          f'{", ".join(p["name"] for p in chosen) or "Add sights to plan a trip around them."}</div>')
        if st.button("Plan with these", key="teal_plan_with", width="stretch", disabled=not chosen):
            st.session_state.plan_form = {**st.session_state.plan_form,
                                          "cities": list(dict.fromkeys(p["city"] for p in chosen)),
                                          "must_see": [p["name"] for p in chosen]}
            st.switch_page(P["plan"])
