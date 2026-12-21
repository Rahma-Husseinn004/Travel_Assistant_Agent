import re
from collections import defaultdict

import streamlit as st
from ui.agent import pending
from ui.components import ROUTE_LABELS, H, chip, esc, header, trace_html
from ui.theme import GOLD, TEAL

ss = st.session_state
P = ss["PAGES"]
runs = [r for r in ss.runs if r.get("trace")]
waiting = pending(ss.plan_thread)
header("Agent insights", "What happened behind each answer, for the demo and the report",
       waiting="1 trip waiting for review" if waiting and waiting["type"] == "itinerary_review" else None)

if not runs:
    H('<div class="nb-empty"><div class="h">No runs yet</div>Ask the travel assistant a question or plan a trip, '
      'then come back to see every step the agent took.</div>')
    if st.button("Open the travel assistant", type="primary"):
        st.switch_page(P["assistant"])
    st.stop()

labels = {r["id"]: f'{r["started"]}  {ROUTE_LABELS.get(r.get("intent"), r.get("intent"))}: {r["question"][:70]}'
          for r in reversed(runs)}
pick = st.selectbox("Run", list(labels), format_func=labels.get, label_visibility="collapsed")
run = next(r for r in runs if r["id"] == pick)
trace = [e for e in run["trace"] if e["node"] != "user"]
names = [e["node"] for e in trace]
grades = [e for e in trace if e["node"] == "grade_documents"]
rel = re.match(r"(\d+)/(\d+)", grades[-1]["detail"]) if grades else None
vals = [e for e in trace if e["node"] == "validate_itinerary"]
review = run.get("review") or ""


def kpi(label, value, note):
    return (f'<div class="nb-kpi"><div class="l">{esc(label)}</div><div class="v">{value}</div>'
            f'<div class="s">{esc(note)}</div></div>')


cols = st.columns(5)
tiles = [
    ("Route", f'<span style="font-size:19px;line-height:1.25;display:block">{esc(ROUTE_LABELS.get(run.get("intent"), "?"))}</span>',
     f'Chosen by the {"LoRA classifier" if run.get("backend") == "lora" else "language model"}'),
    ("Retrieval", f"{rel.group(1)} of {rel.group(2)}" if rel else "Not needed",
     f"Relevant in the last of {len(grades)} searches" if rel else "This route needs no search"),
    ("Self-correction", f'{names.count("rewrite_query")} rewrites',
     f'{sum(1 for e in trace if e["node"] == "plan_itinerary" and str(e["detail"]).startswith("revision"))} plan repairs, '
     f'{max(0, names.count("generate_answer") - 1)} answer retries'),
    ("Human review", {"pending": chip("Pending", "warn"), "approved": chip("Approved", "ok"),
                      "rejected": chip("Rejected", "bad"), "revision_requested": chip("Changes asked", "warn")}.get(review, "None"),
     "Plan approval before delivery" if review else "No approval needed"),
    ("Latency", f'{run["latency"]:.1f} s', "Not counting time waiting for you"),
]
for c, (lab, v, n) in zip(cols, tiles):
    with c.container(key=f"card_kpi_{lab[:4]}"):
        H(kpi(lab, v, n))

left, right = st.columns([1.1, 1], gap="large")
with left:
    with st.container(key="card_trace"):
        H(f'<div style="display:flex;justify-content:space-between;margin-bottom:10px"><div class="nb-h">Steps of this run</div>'
          f'<div class="nb-muted">{esc(run["question"][:50])}</div></div>' + trace_html(trace))
        if run.get("reason"):
            st.caption(f"Why this route: {run['reason']}")
with right:
    with st.container(key="card_sources"):
        H('<div class="nb-h">Sources used in the answer</div>')
        if run.get("documents"):
            rows = "".join(f'<tr><td style="padding:6px 0">{esc(src)}</td><td class="nb-muted">{esc(sec)}</td></tr>'
                           for src, sec in run["documents"][:8])
            H(f'<table style="width:100%;font-size:13px;border-collapse:collapse">{rows}</table>')
        else:
            H('<div class="nb-muted">No retrieved sources for this run.</div>')
    if vals:
        with st.container(key="card_validator"):
            first, last = vals[0].get("errors", 0), vals[-1].get("errors", 0)
            blocks = "".join('<div style="flex:1;height:14px;border-radius:3px;background:#C9705F"></div>' for _ in range(min(first, 12)))
            H(f'<div class="nb-h">Itinerary checker</div>'
              f'<div style="display:flex;gap:12px;align-items:center;margin-top:8px"><div class="nb-muted" style="width:96px">First draft</div>'
              f'<div style="flex:1;display:flex;gap:4px">{blocks or "<div style=flex:1></div>"}</div><div style="width:70px;text-align:right;'
              f'font-size:13px">{first} errors</div></div><div style="display:flex;gap:12px;align-items:center;margin-top:8px">'
              f'<div class="nb-muted" style="width:96px">Final draft</div><div style="flex:1;height:14px;border-radius:3px;'
              f'background:{"#E3EFE5" if not last else "#C9705F"}"></div><div style="width:70px;text-align:right;font-size:13px;'
              f'font-weight:700;color:{"#3F6F4C" if not last else "#9C3426"}">{last} errors</div></div>')
    with st.container(key="card_latency"):
        by = defaultdict(list)
        for r in runs:
            by[ROUTE_LABELS.get(r.get("intent"), "?")].append(r["latency"])
        mx = max((sum(v) / len(v) for v in by.values()), default=1) or 1
        bars = "".join(
            f'<div style="display:flex;align-items:center;gap:10px;margin-top:8px"><div style="width:150px;font-size:12.5px">{esc(k)}</div>'
            f'<div style="flex:1;height:12px;background:#EFE5D4;border-radius:6px"><div style="width:{(sum(v) / len(v)) / mx * 100:.0f}%;'
            f'height:12px;border-radius:6px;background:{GOLD if k == "Trip planning" else TEAL}"></div></div>'
            f'<div class="nb-tab" style="width:52px;text-align:right;font-size:12.5px">{sum(v) / len(v):.1f} s</div></div>'
            for k, v in sorted(by.items(), key=lambda kv: sum(kv[1]) / len(kv[1])))
        H(f'<div style="display:flex;justify-content:space-between"><div class="nb-h">Average latency by route</div>'
          f'<div class="nb-muted">{len(runs)} runs this session</div></div>{bars}')
