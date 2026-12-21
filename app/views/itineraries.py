import json

import streamlit as st
from ui.agent import pending, thread_state
from ui.components import ANKH, H, chip, esc, header
from ui.illustrations import CITY_SCENE, ill
from ui.store import delete_trip, duplicate_trip, list_trips, when

P = st.session_state["PAGES"]
ss = st.session_state
header("My itineraries", "Every plan you approved, ready to open, duplicate or download")
trips = list_trips()
review = pending(ss.plan_thread)

top_l, top_r = st.columns([3, 1], vertical_alignment="center")
with top_l:
    st.segmented_control("Show", [f"All {len(trips) + (1 if review else 0)}", f"Approved {len(trips)}",
                                  f"In review {1 if review else 0}"], default=f"All {len(trips) + (1 if review else 0)}",
                         key="its_filter", label_visibility="collapsed")
with top_r:
    if st.button("Plan a new trip", type="primary", width="stretch", icon=":material/add:"):
        ss.plan_done = None
        st.switch_page(P["plan"])
flt = (ss.get("its_filter") or "All").split()[0]

if review and review["type"] == "itinerary_review" and flt in ("All", "In"):
    itin = thread_state(ss.plan_thread).get("itinerary") or {}
    with st.container(key="card_review_row"):
        c0, c1, c2 = st.columns([1, 4, 1.4], vertical_alignment="center")
        with c0:
            H(ill("luxor", 92, 10))
        with c1:
            H(f'<div style="display:flex;gap:10px;align-items:center"><div class="nb-h" style="font-size:17px;margin:0">'
              f'{esc(itin.get("title", "Your trip"))}</div>{chip("In review", "warn")}</div>'
              f'<div class="nb-muted">{len(itin.get("days", []))} days, estimated '
              f'{(itin.get("cost") or {}).get("total_usd", 0):,} USD, waiting for your approval</div>')
        with c2:
            if st.button("Review now", key="teal_review_now", width="stretch"):
                st.switch_page(P["plan"])

shown = trips if flt in ("All", "Approved") else []
for t in shown:
    itin = json.loads(t["itinerary"] or "{}")
    first_city = (t["cities"] or "Cairo").split(",")[0].strip()
    with st.container(key=f"card_trip_{t['id']}"):
        c0, c1, c2 = st.columns([1, 3.6, 2.6], vertical_alignment="center")
        with c0:
            H(ill(CITY_SCENE.get(first_city, "giza"), 92, 10))
        with c1:
            H(f'<div style="display:flex;gap:10px;align-items:center"><div class="nb-h" style="font-size:17px;margin:0">'
              f'{esc(t["name"])}</div>{chip("Approved", "ok")}</div><div class="nb-muted" style="font-size:13.5px">'
              f'{esc(t["cities"])}</div><div class="nb-tab" style="font-size:12.5px;margin-top:4px;display:flex;gap:18px;'
              f'flex-wrap:wrap"><span>{esc(t["dates"] or "Dates not set")}</span><span><b>{t["days"]}</b> days</span>'
              f'<span>Estimated <b>{t["cost"]:,} USD</b></span><span class="nb-muted">Updated {when(t["updated"])}</span></div>')
        with c2:
            b1, b2, b3, b4 = st.columns([1.3, 1, 1, 0.8])
            ok = f"open_{t['id']}"
            if b1.button("Close" if ss.get(ok) else "Open", key=f"teal_{ok}", width="stretch"):
                ss[ok] = not ss.get(ok)
                st.rerun()
            opened = ss.get(ok, False)
            if b2.button("", icon=":material/content_copy:", key=f"dup_{t['id']}", help="Duplicate this trip", width="stretch"):
                duplicate_trip(t["id"])
                st.rerun()
            b3.download_button("", t["plan_md"] or "", file_name=f"{t['name'][:40]}.md", key=f"dl_{t['id']}", icon=":material/download:",
                               help="Download the plan as a Markdown file", width="stretch")
            with b4.popover("⋯", width="stretch"):
                st.caption("Delete this trip? This can't be undone.")
                if st.button("Delete trip", key=f"danger_del_{t['id']}", width="stretch"):
                    delete_trip(t["id"])
                    st.rerun()
        if opened:
            st.markdown(t["plan_md"] or "_No plan text saved._")

if not shown and not (review and flt in ("All", "In")):
    H(f'<div class="nb-empty">{ANKH}<div class="h">No saved trips yet</div>Plans are saved automatically when you '
      'approve them in Plan my trip.</div>')
elif shown:
    with st.container(key="mist_note"):
        H(f'<div style="display:flex;gap:12px;align-items:center">{ANKH}<div class="nb-muted" style="color:#173B43">'
          'Plans are saved automatically when you approve them. Delete is under the ⋯ menu and asks you to confirm.</div></div>')
